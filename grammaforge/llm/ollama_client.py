"""
grammaforge/llm/ollama_client.py

Ollama local LLM client. Talks to localhost:11434 (or OLLAMA_HOST).
Model configured via OLLAMA_MODEL env var or constructor argument.
Data never leaves the machine — is_local = True.
"""
from __future__ import annotations

import os
import time
import httpx

from grammaforge.llm.base import LLMClient


class OllamaClient(LLMClient):

    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._model = model or os.environ.get("OLLAMA_MODEL", "llama3")
        self._host = (host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        self._timeout = timeout
        self._http = httpx.Client(timeout=self._timeout, trust_env=False)

    def name(self) -> str:
        return f"Ollama ({self._model})"

    @property
    def is_local(self) -> bool:
        return True

    # ------------------------------------------------------------------
    # Discovery helpers (used by Streamlit UI & CLI)
    # ------------------------------------------------------------------

    @staticmethod
    def default_host() -> str:
        return os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

    @classmethod
    def is_available(cls, host: str | None = None, timeout: float = 3.0) -> bool:
        h = (host or cls.default_host()).rstrip("/")
        try:
            with httpx.Client(timeout=timeout, trust_env=False) as c:
                resp = c.get(f"{h}/api/tags")
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    @classmethod
    def list_models(cls, host: str | None = None, timeout: float = 3.0) -> list[str]:
        h = (host or cls.default_host()).rstrip("/")
        try:
            with httpx.Client(timeout=timeout, trust_env=False) as c:
                resp = c.get(f"{h}/api/tags")
            resp.raise_for_status()
            models = resp.json().get("models", [])
            return [m.get("name", "") for m in models if m.get("name")]
        except httpx.HTTPError:
            return []

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------

    def warm_up(self) -> None:
        """Load the model into memory so the first real request is not slow."""
        self._http.post(f"{self._host}/api/generate", json={
            "model": self._model, "prompt": "ok", "stream": False, "keep_alive": "10m",
            "options": {"num_predict": 1}})

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        url = f"{self._host}/api/generate"
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m",
            "options": {"num_predict": max_tokens, "temperature": 0.7},
        }
        last_err: Exception | None = None
        for attempt in range(5):
            try:
                resp = self._http.post(url, json=payload)
                if resp.status_code == 404:
                    raise RuntimeError(
                        f"Ollama model '{self._model}' not found. "
                        f"Pull it first with: ollama pull {self._model}"
                    )
                if resp.status_code in (429, 500, 502, 503, 504):
                    # Transient llama-server slot/busy 5xx — exponential backoff and retry
                    last_err = RuntimeError(f"Ollama HTTP {resp.status_code}: {resp.text[:200]}")
                    time.sleep(min(8.0, 1.0 * (2 ** attempt)))
                    continue
                resp.raise_for_status()
                data = resp.json()
                return data.get("response", "")
            except (httpx.ConnectError, httpx.ConnectTimeout) as e:
                # Daemon not reachable: fail fast instead of backing off for ~20 s per call
                last_err = e
                if attempt >= 1:
                    break
                time.sleep(1.0)
            except httpx.HTTPError as e:
                last_err = e
                time.sleep(min(8.0, 1.0 * (2 ** attempt)))
        raise RuntimeError(
            f"Ollama request failed after retries: {last_err}. "
            f"Is Ollama running at {self._host}?"
        ) from last_err
