"""
grammaforge/llm/ollama_client.py

Ollama local LLM client. Talks to localhost:11434 (or OLLAMA_HOST).
Model configured via OLLAMA_MODEL env var or constructor argument.
Data never leaves the machine — is_local = True.
"""
from __future__ import annotations

import json
import os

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
        self._host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self._timeout = timeout

    def name(self) -> str:
        return f"Ollama ({self._model})"

    @property
    def is_local(self) -> bool:
        return True

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        url = f"{self._host}/api/generate"
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": max_tokens, "temperature": 0.8},
        }
        try:
            resp = httpx.post(url, json=payload, timeout=self._timeout)
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", "")
        except httpx.HTTPError as e:
            raise RuntimeError(
                f"Ollama request failed: {e}. "
                f"Is Ollama running at {self._host}?"
            ) from e
