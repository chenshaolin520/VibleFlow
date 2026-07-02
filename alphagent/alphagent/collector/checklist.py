from __future__ import annotations

from copy import deepcopy
from typing import Any


class CompletenessChecklist:
    INITIAL_CHECKLIST: dict[str, dict[str, dict[str, Any]]] = {
        "basic_info": {
            "workflow_id": {"status": "pending", "confidence": 0},
            "workflow_name": {"status": "pending", "confidence": 0},
            "description": {"status": "pending", "confidence": 0},
        },
        "process_structure": {
            "start_events": {"status": "pending", "count": 0},
            "end_events": {"status": "pending", "count": 0},
            "activities": {"status": "pending", "count": 0},
            "gateways": {"status": "pending", "count": 0},
            "connections": {"status": "pending", "count": 0},
        },
        "roles": {
            "role_definitions": {"status": "pending", "count": 0},
        },
        "tools": {
            "tool_definitions": {"status": "pending", "count": 0},
        },
    }

    @classmethod
    def get_initial(cls) -> dict[str, Any]:
        return deepcopy(cls.INITIAL_CHECKLIST)

    @classmethod
    def update(
        cls,
        checklist: dict[str, Any],
        field_path: str,
        status: str,
        *,
        confidence: float = 0,
    ) -> dict[str, Any]:
        parts = field_path.split(".")
        if len(parts) < 2:
            return checklist

        section, field = parts[0], parts[1]
        section_data = checklist.get(section, {})
        field_status = section_data.get(field)

        if not isinstance(field_status, dict):
            return checklist

        if "confidence" in field_status:
            field_status["status"] = status
            field_status["confidence"] = confidence
        elif "count" in field_status:
            if status == "completed":
                field_status["status"] = "completed"
            field_status["count"] = max(field_status.get("count", 0), 1)

        return checklist

    @classmethod
    def from_collected_data(cls, collected_data: dict[str, Any]) -> dict[str, Any]:
        checklist = cls.get_initial()
        basic = collected_data.get("basic_info") or {}
        process = collected_data.get("process_structure") or {}
        roles = collected_data.get("roles") or {}
        tools = collected_data.get("tools") or {}

        for field in ("workflow_id", "workflow_name", "description"):
            if basic.get(field):
                cls.update(checklist, f"basic_info.{field}", "completed", confidence=0.8)

        for field in ("start_events", "end_events", "activities", "gateways", "connections"):
            items = process.get(field) or []
            if items:
                checklist["process_structure"][field]["status"] = "completed"
                checklist["process_structure"][field]["count"] = len(items)

        role_defs = roles.get("role_definitions") or roles.get("definitions") or []
        if role_defs:
            checklist["roles"]["role_definitions"]["status"] = "completed"
            checklist["roles"]["role_definitions"]["count"] = len(role_defs)

        tool_defs = tools.get("tool_definitions") or tools.get("definitions") or []
        if tool_defs:
            checklist["tools"]["tool_definitions"]["status"] = "completed"
            checklist["tools"]["tool_definitions"]["count"] = len(tool_defs)

        return checklist

    @classmethod
    def is_complete(cls, checklist: dict[str, Any]) -> bool:
        for section in checklist.values():
            for field_status in section.values():
                if isinstance(field_status, dict) and field_status.get("status") == "pending":
                    return False
        return True

    @classmethod
    def get_pending_fields(cls, checklist: dict[str, Any]) -> list[str]:
        pending: list[str] = []
        for section, fields in checklist.items():
            for field, status in fields.items():
                if isinstance(status, dict) and status.get("status") == "pending":
                    pending.append(f"{section}.{field}")
        return pending

    @classmethod
    def format_for_prompt(cls, checklist: dict[str, Any]) -> str:
        pending = cls.get_pending_fields(checklist)
        if not pending:
            return "完整性清单：所有 MVP 字段已填写。"
        return f"完整性清单待填字段：{', '.join(pending)}"
