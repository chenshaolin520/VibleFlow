from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ToolResult:
    tool_call_id: str
    content: str


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class LLMResponse:
    text: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop_reason: str = ""
    usage: TokenUsage = field(default_factory=TokenUsage)

    @property
    def has_tool_calls(self) -> bool:
        return len(self.tool_calls) > 0


@dataclass
class Message:
    role: Literal["user", "assistant"]
    content: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_results: list[ToolResult] | None = None


def message_to_dict(message: Message) -> dict[str, Any]:
    data: dict[str, Any] = {"role": message.role}
    if message.content is not None:
        data["content"] = message.content
    if message.tool_calls:
        data["tool_calls"] = [
            {"id": call.id, "name": call.name, "arguments": call.arguments}
            for call in message.tool_calls
        ]
    if message.tool_results:
        data["tool_results"] = [
            {"tool_call_id": result.tool_call_id, "content": result.content}
            for result in message.tool_results
        ]
    return data


def message_from_dict(data: dict[str, Any]) -> Message:
    tool_calls = None
    if data.get("tool_calls"):
        tool_calls = [
            ToolCall(
                id=item["id"],
                name=item["name"],
                arguments=item.get("arguments", {}),
            )
            for item in data["tool_calls"]
        ]

    tool_results = None
    if data.get("tool_results"):
        tool_results = [
            ToolResult(
                tool_call_id=item["tool_call_id"],
                content=item["content"],
            )
            for item in data["tool_results"]
        ]

    return Message(
        role=data["role"],
        content=data.get("content"),
        tool_calls=tool_calls,
        tool_results=tool_results,
    )


def tool_result_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)
