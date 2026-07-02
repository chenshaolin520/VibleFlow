from __future__ import annotations

from typing import Any


def validate_cross_file(collected_data: dict[str, Any]) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    roles = collected_data.get("roles") or {}
    role_definitions = roles.get("role_definitions") or roles.get("definitions") or []
    role_ids = {r.get("role_id") for r in role_definitions if isinstance(r, dict) and r.get("role_id")}

    if not role_ids:
        return errors

    process = collected_data.get("process_structure") or {}
    for activity in process.get("activities", []):
        if not isinstance(activity, dict):
            continue
        actor = activity.get("actor")
        activity_id = activity.get("activity_id", "?")
        if actor and actor not in role_ids:
            errors.append(
                {
                    "type": "invalid_actor",
                    "field": f"activities.{activity_id}.actor",
                    "message": f"活动 '{activity_id}' 的执行者 '{actor}' 未在 roles 中定义",
                    "severity": "error",
                    "details": {"reference": actor},
                }
            )

    workflow_id = (
        collected_data.get("basic_info", {}).get("workflow_id")
        or process.get("process_id")
    )
    data_model = collected_data.get("data_model") or {}
    if data_model.get("workflow_id") and workflow_id and data_model["workflow_id"] != workflow_id:
        errors.append(
            {
                "type": "workflow_id_mismatch",
                "field": "data_model.workflow_id",
                "message": "data_model.workflow_id 与 process_id 不一致",
                "severity": "error",
            }
        )

    return errors
