"""LLM provider abstraction for future OpenAI, Ollama, Gemini plugins."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Optional


@dataclass
class ExecutionOptions:
    conversation_id: str
    session_id: str
    timeout_seconds: int = 300
    user_id: Optional[str] = None


@dataclass
class ProviderHealth:
    healthy: bool
    message: str
    version: Optional[str] = None


class LLMProvider(ABC):
    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        pass

    @abstractmethod
    async def execute_stream(
        self, prompt: str, options: ExecutionOptions
    ) -> AsyncIterator[str]:
        pass

    async def execute(self, prompt: str, options: ExecutionOptions) -> str:
        parts: list[str] = []
        async for chunk in self.execute_stream(prompt, options):
            parts.append(chunk)
        return "".join(parts)
