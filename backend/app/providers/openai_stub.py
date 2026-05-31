"""OpenAI provider stub — Phase 4 plugin."""

from collections.abc import AsyncIterator

from app.providers.base import ExecutionOptions, LLMProvider, ProviderHealth


class OpenAIProvider(LLMProvider):
    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(healthy=False, message="Not implemented — Phase 4")

    async def execute_stream(
        self, prompt: str, options: ExecutionOptions
    ) -> AsyncIterator[str]:
        yield "[OpenAI provider not configured]"
        if False:
            yield  # pragma: no cover
