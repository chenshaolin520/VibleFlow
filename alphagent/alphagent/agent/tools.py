from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from alphagent.collector.updater import DataUpdater
from alphagent.llm.types import ToolCall, ToolDefinition
from alphagent.validator.schema import ValidationGate


def get_tool_definitions() -> list[ToolDefinition]:
    return [
        ToolDefinition(
            name="write_field",
            description="写入字段值到 collected_data",
            input_schema={
                "type": "object",
                "properties": {
                    "field_path": {
                        "type": "string",
                        "description": "字段路径，如：basic_info.workflow_name",
                    },
                    "value": {
                        "description": "字段值，可以是对象、数组或基础类型",
                    },
                    "source": {
                        "type": "string",
                        "description": "来源说明：用户直接描述/推断/默认值",
                    },
                },
                "required": ["field_path", "value"],
            },
        ),
        ToolDefinition(
            name="validate_all",
            description="验证 collected_data 中 process_structure 的完整性和一致性",
            input_schema={"type": "object", "properties": {}},
        ),
    ]


@dataclass
class ToolExecutionResult:
    payload: dict[str, Any]
    collected_data: dict[str, Any] | None = None


class ToolExecutor:
    def __init__(
        self,
        *,
        data_updater: DataUpdater | None = None,
        validator: ValidationGate | None = None,
    ):
        self.data_updater = data_updater or DataUpdater()
        self.validator = validator or ValidationGate()

    def execute(
        self,
        tool_call: ToolCall,
        collected_data: dict[str, Any],
    ) -> ToolExecutionResult:
        if tool_call.name == "write_field":
            return self._execute_write_field(tool_call, collected_data)
        if tool_call.name == "validate_all":
            return self._execute_validate_all(collected_data)
        return ToolExecutionResult(
            payload={
                "status": "error",
                "message": f"未知工具: {tool_call.name}",
            }
        )

    def _execute_write_field(
        self,
        tool_call: ToolCall,
        collected_data: dict[str, Any],
    ) -> ToolExecutionResult:
        field_path = tool_call.arguments.get("field_path")
        value = tool_call.arguments.get("value")
        source = tool_call.arguments.get("source", "user")

        if not field_path:
            return ToolExecutionResult(
                payload={
                    "status": "error",
                    "message": "缺少 field_path",
                }
            )

        updated_data = self.data_updater.update(
            collected_data,
            field_path,
            value,
            source,
        )
        return ToolExecutionResult(
            payload={
                "status": "success",
                "field_path": field_path,
            },
            collected_data=updated_data,
        )

    def _execute_validate_all(self, collected_data: dict[str, Any]) -> ToolExecutionResult:
        validation_result = self.validator.validate(
            collected_data.get("process_structure", {})
        )
        return ToolExecutionResult(
            payload={
                "status": "success" if validation_result["valid"] else "error",
                "valid": validation_result["valid"],
                "errors": validation_result["errors"],
                "error_count": validation_result["error_count"],
                "error_summary": validation_result["error_summary"],
            }
        )
