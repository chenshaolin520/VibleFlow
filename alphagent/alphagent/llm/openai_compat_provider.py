from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from alphagent.llm.types import LLMResponse, Message, ToolCall, ToolDefinition, TokenUsage


class OpenAICompatProvider:
    def __init__(self, *, api_key: str, model: str, base_url: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def chat(
        self,
        *,
        system: str,
        messages: list[Message],
        tools: list[ToolDefinition],
        max_tokens: int = 4096,
    ) -> LLMResponse:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system}, *self._to_openai_messages(messages)],
            tools=[self._to_openai_tool(tool) for tool in tools] if tools else None,
        )

        choice = response.choices[0]
        message = choice.message
        tool_calls: list[ToolCall] = []

        if message.tool_calls:
            for call in message.tool_calls:
                arguments = call.function.arguments
                if isinstance(arguments, str):
                    arguments = json.loads(arguments) if arguments else {}
                tool_calls.append(
                    ToolCall(
                        id=call.id,
                        name=call.function.name,
                        arguments=arguments if isinstance(arguments, dict) else {},
                    )
                )

        usage = TokenUsage()
        if response.usage:
            usage = TokenUsage(
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        return LLMResponse(
            text=message.content,
            tool_calls=tool_calls,
            stop_reason=choice.finish_reason or "",
            usage=usage,
        )

    @staticmethod
    def _to_openai_tool(tool: ToolDefinition) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
            },
        }

    @staticmethod
    def _to_openai_messages(messages: list[Message]) -> list[dict[str, Any]]:
        converted: list[dict[str, Any]] = []

        for message in messages:
            if message.role == "assistant":
                payload: dict[str, Any] = {
                    "role": "assistant",
                    "content": message.content,
                }
                if message.tool_calls:
                    payload["tool_calls"] = [
                        {
                            "id": call.id,
                            "type": "function",
                            "function": {
                                "name": call.name,
                                "arguments": json.dumps(call.arguments, ensure_ascii=False),
                            },
                        }
                        for call in message.tool_calls
                    ]
                converted.append(payload)
                continue

            if message.tool_results:
                for result in message.tool_results:
                    converted.append(
                        {
                            "role": "tool",
                            "tool_call_id": result.tool_call_id,
                            "content": result.content,
                        }
                    )
                continue

            converted.append(
                {
                    "role": "user",
                    "content": message.content or "",
                }
            )

        return converted
