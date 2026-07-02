from __future__ import annotations

from pathlib import Path
from typing import Any

from alphagent.agent.tools import ToolExecutor, get_tool_definitions
from alphagent.collector.checklist import CompletenessChecklist
from alphagent.collector.normalize import normalize_collected_data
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
        "roles": {"role_definitions": []},
        "tools": {"tool_definitions": []},
        "events": {},
        "rules": {},
        "data_model": {},
    }


def build_system_prompt(collected_data: dict[str, Any]) -> str:
    checklist = CompletenessChecklist.from_collected_data(collected_data)
    return (
        f"{get_system_prompt()}\n\n"
        f"{CompletenessChecklist.format_for_prompt(checklist)}"
    )


def finalize_chat_result(
    collected_data: dict[str, Any],
    *,
    agent_message: str,
    messages: list[dict[str, Any]],
    model: str,
    usage: dict[str, int],
    validator: ValidationGate | None = None,
) -> dict[str, Any]:
    gate = validator or ValidationGate()
    normalized = normalize_collected_data(collected_data)
    checklist = CompletenessChecklist.from_collected_data(normalized)
    validation_result = gate.validate_collected_data(normalized)

    return {
        "agent_message": agent_message,
        "collected_data": normalized,
        "messages": messages,
        "model": model,
        "usage": usage,
        "checklist": checklist,
        "is_complete": CompletenessChecklist.is_complete(checklist),
        "validation_result": validation_result,
        "is_valid": validation_result["valid"],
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
        else:
            collected_data = normalize_collected_data(collected_data)

        history = [message_from_dict(item) for item in (messages or [])]
        history.append(Message(role="user", content=user_message))

        usage = {"input_tokens": 0, "output_tokens": 0}

        for _ in range(self.max_tool_rounds):
            response = self.llm.chat(
                system=build_system_prompt(collected_data),
                messages=history,
                tools=self.tools,
            )
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }

            if not response.has_tool_calls:
                history.append(Message(role="assistant", content=response.text or ""))
                return finalize_chat_result(
                    collected_data,
                    agent_message=response.text or "",
                    messages=[message_to_dict(item) for item in history],
                    model=self.model,
                    usage=usage,
                    validator=self.validator,
                )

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
