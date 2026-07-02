from __future__ import annotations

from pathlib import Path
from typing import Any

from alphagent.agent.tools import ToolExecutor, get_tool_definitions
from alphagent.collector.updater import DataUpdater
from alphagent.llm.base import LLMProvider
from alphagent.llm.factory import create_llm_provider
from alphagent.llm.types import Message, ToolResult, message_from_dict, message_to_dict, tool_result_payload
from alphagent.prompts import get_system_prompt
from alphagent.validator.schema import ValidationGate


def default_collected_data() -> dict[str, Any]:
    return {
        "basic_info": {},
        "process_structure": {
            "start_events": [],
            "end_events": [],
            "activities": [],
            "gateways": [],
            "connections": [],
        },
    }


class CollaborativeDialogueAgent:
    def __init__(
        self,
        llm: LLMProvider,
        *,
        validator: ValidationGate | None = None,
        data_updater: DataUpdater | None = None,
        max_tool_rounds: int = 8,
    ):
        self.llm = llm
        self.validator = validator or ValidationGate()
        self.tool_executor = ToolExecutor(
            data_updater=data_updater or DataUpdater(),
            validator=self.validator,
        )
        self.max_tool_rounds = max_tool_rounds
        self.tools = get_tool_definitions()

    @classmethod
    def from_config(
        cls,
        model: str | None = None,
        config_path: Path | None = None,
        **kwargs: Any,
    ) -> "CollaborativeDialogueAgent":
        llm = create_llm_provider(model, config_path)
        return cls(llm=llm, **kwargs)

    @property
    def model(self) -> str:
        return self.llm.model

    def chat(
        self,
        conversation_id: str,
        user_message: str,
        collected_data: dict[str, Any] | None = None,
        messages: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        del conversation_id

        if collected_data is None:
            collected_data = default_collected_data()

        history = [message_from_dict(item) for item in (messages or [])]
        history.append(Message(role="user", content=user_message))

        for _ in range(self.max_tool_rounds):
            response = self.llm.chat(
                system=get_system_prompt(),
                messages=history,
                tools=self.tools,
            )

            if not response.has_tool_calls:
                history.append(Message(role="assistant", content=response.text or ""))
                return {
                    "agent_message": response.text or "",
                    "collected_data": collected_data,
                    "messages": [message_to_dict(item) for item in history],
                    "model": self.model,
                    "usage": {
                        "input_tokens": response.usage.input_tokens,
                        "output_tokens": response.usage.output_tokens,
                    },
                }

            tool_results: list[ToolResult] = []
            for tool_call in response.tool_calls:
                execution = self.tool_executor.execute(tool_call, collected_data)
                if execution.collected_data is not None:
                    collected_data = execution.collected_data
                tool_results.append(
                    ToolResult(
                        tool_call_id=tool_call.id,
                        content=tool_result_payload(execution.payload),
                    )
                )

            history.append(
                Message(
                    role="assistant",
                    content=response.text,
                    tool_calls=response.tool_calls,
                )
            )
            history.append(Message(role="user", tool_results=tool_results))

        raise RuntimeError(
            f"Agent exceeded max tool rounds ({self.max_tool_rounds}) without a final reply"
        )
