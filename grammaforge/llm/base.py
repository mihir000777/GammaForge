"""
grammaforge/llm/base.py  — Abstract LLM client interface.
"""
from __future__ import annotations
from abc import ABC, abstractmethod


class LLMClient(ABC):

    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        """Send prompt, return generated text."""

    @abstractmethod
    def name(self) -> str:
        """Human-readable backend name."""

    @property
    def is_local(self) -> bool:
        """True if data never leaves the machine (mock / ollama)."""
        return True
