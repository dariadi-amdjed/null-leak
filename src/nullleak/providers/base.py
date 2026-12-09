"""Common asynchronous LLM provider interface."""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str) -> str:
        """Generate a text response from a prompt."""
        raise NotImplementedError
