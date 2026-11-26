"""
grammaforge/llm/openai_client.py

OpenAI-compatible LLM client. Reads all config from environment:
  OPENAI_API_KEY    — required
  OPENAI_BASE_URL   — optional, defaults to OpenAI's endpoint
  OPENAI_MODEL      — required (no hardcoded default, amendment #10)

Raises RuntimeError if OPENAI_API_KEY or OPENAI_MODEL are not set.
"""
from __future__ import annotations

import os

from grammaforge.llm.base import LLMClient


class OpenAIClient(LLMClient):

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY", "")
        model = os.environ.get("OPENAI_MODEL", "")
        base_url = os.environ.get("OPENAI_BASE_URL", "")

        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY environment variable is not set. "
                "Set it before using the OpenAI backend."
            )
        if not model:
            raise RuntimeError(
                "OPENAI_MODEL environment variable is not set. "
                "Example: set OPENAI_MODEL=gpt-4o  (amendment #10: no hardcoded default)"
            )

        import openai  # noqa: PLC0415 — deferred to avoid import errors if not installed

        kwargs: dict = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url

        self._client = openai.OpenAI(**kwargs)
        self._model = model

    def name(self) -> str:
        return f"OpenAI ({self._model})"

    @property
    def is_local(self) -> bool:
        return False

    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.8,
        )
        return response.choices[0].message.content or ""
