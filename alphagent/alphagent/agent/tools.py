from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from alphagent.collector.normalize import normalize_collected_data
from alphagent.collector.updater import DataUpdater
from alphagent.exporter.knowledge_kit import export_knowledge_kit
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
            name="update_field",
            description="增量更新字段值（合并对象字段，不覆盖无关键）",
            input_schema={
                "type": "object",
                "properties": {
                    "field_path": {
                        "type": "string",
                        "description": "字段路径，如：basic_info 或 process_structure",
                    },
                    "delta": {
                        "type": "object",
                        "description": "增量更新内容",
                    },
                    "source": {
                        "type": "string",
                        "description": "来源说明",
                    },
                },
                "required": ["field_path", "delta"],
            },
        ),
        ToolDefinition(
            name="validate_all",
            description="验证 collected_data 中 process_structure 的完整性和一致性",
            input_schema={"type": "object", "properties": {}},
        ),
        ToolDefinition(
            name="generate_document",
            description="生成知识包文档（process/roles/tools/all）",
            input_schema={
                "type": "object",
                "properties": {
                    "document_type": {
                        "type": "string",
                        "description": "文档类型：process、roles、tools 或 all",
                    },
                },
                "required": ["document_type"],
            },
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
        if tool_call.name == "update_field":
            return self._execute_update_field(tool_call, collected_data)
        if tool_call.name == "validate_all":
            return self._execute_validate_all(collected_data)
        if tool_call.name == "generate_document":
            return self._execute_generate_document(tool_call, collected_data)
        return ToolExecutionResult(
            payload={
                "status": "error",
                "message": f"未知工具: {tool_call.name}",
            }
        )

    def _finalize_data(self, collected_data: dict[str, Any]) -> dict[str, Any]:
        return normalize_collected_data(collected_data)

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
        updated_data = self._finalize_data(updated_data)
        return ToolExecutionResult(
            payload={
                "status": "success",
                "field_path": field_path,
            },
            collected_data=updated_data,
        )

    def _execute_update_field(
        self,
        tool_call: ToolCall,
        collected_data: dict[str, Any],
    ) -> ToolExecutionResult:
        field_path = tool_call.arguments.get("field_path")
        delta = tool_call.arguments.get("delta")
        source = tool_call.arguments.get("source", "user")

        if not field_path or delta is None:
            return ToolExecutionResult(
                payload={
                    "status": "error",
                    "message": "缺少 field_path 或 delta",
                }
            )

        updated_data = self.data_updater.update_delta(
            collected_data,
            field_path,
            delta,
            source,
        )
        updated_data = self._finalize_data(updated_data)
        return ToolExecutionResult(
            payload={
                "status": "success",
                "field_path": field_path,
            },
            collected_data=updated_data,
        )

    def _execute_validate_all(self, collected_data: dict[str, Any]) -> ToolExecutionResult:
        normalized = self._finalize_data(collected_data)
        validation_result = self.validator.validate_collected_data(normalized)
        return ToolExecutionResult(
            payload={
                "status": "success" if validation_result["valid"] else "error",
                "valid": validation_result["valid"],
                "errors": validation_result["errors"],
                "error_count": validation_result["error_count"],
                "warning_count": validation_result.get("warning_count", 0),
                "error_summary": validation_result["error_summary"],
            },
            collected_data=normalized,
        )

    def _execute_generate_document(
        self,
        tool_call: ToolCall,
        collected_data: dict[str, Any],
    ) -> ToolExecutionResult:
        document_type = (tool_call.arguments.get("document_type") or "all").lower()
        normalized = self._finalize_data(collected_data)
        files = export_knowledge_kit(normalized)

        if document_type == "all":
            selected = files
        else:
            key = f"{document_type}.yaml"
            selected = {key: files[key]} if key in files else {}

        if not selected:
            return ToolExecutionResult(
                payload={
                    "status": "error",
                    "message": f"无法生成文档类型: {document_type}",
                },
                collected_data=normalized,
            )

        return ToolExecutionResult(
            payload={
                "status": "success",
                "document_type": document_type,
                "files": selected,
            },
            collected_data=normalized,
        )
