from __future__ import annotations

from typing import Protocol

from alphagent.llm.types import LLMResponse, Message, ToolDefinition


class LLMProvider(Protocol):
    model: str

    def chat(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolDefinition],
        max_tokens: int = 4096,
    ) -> LLMResponse:
        ...
