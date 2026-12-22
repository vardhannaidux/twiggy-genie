"""Moves to the next AI provider when one cannot answer."""

from collections.abc import AsyncIterator, Sequence

from genie_agent.llm.base import LanguageModel, ModelUnavailableError, Prompt, Reply, Restart, TextDelta


class WithBackup:
    def __init__(self, models: Sequence[LanguageModel]) -> None:
        self._models = models

    async def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Restart | Reply]:
        """Each provider withdraws its own half answer before it gives up."""
        for model in self._models:
            try:
                async for event in model.stream(prompt):
                    yield event
                return
            except ModelUnavailableError:
                continue
        raise ModelUnavailableError
