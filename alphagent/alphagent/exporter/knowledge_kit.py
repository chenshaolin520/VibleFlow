from __future__ import annotations

import json
from typing import Any

import yaml

from alphagent.collector.normalize import normalize_collected_data


def export_knowledge_kit(collected_data: dict[str, Any]) -> dict[str, str]:
    """Export knowledge kit files as YAML/JSON strings."""
    data = normalize_collected_data(collected_data)
    process = data.get("process_structure") or {}
    roles = data.get("roles") or {}
    tools = data.get("tools") or {}
    events = data.get("events") or {}
    rules = data.get("rules") or {}
    data_model = data.get("data_model") or {}

    files: dict[str, str] = {}

    if process.get("process_id") or process.get("activities") or process.get("start_events"):
        files["process.yaml"] = yaml.dump(
            {"process": process},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )

    role_definitions = roles.get("role_definitions") or roles.get("definitions") or []
    if role_definitions:
        files["roles.yaml"] = yaml.dump(
            {"roles": role_definitions},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )

    tool_definitions = tools.get("tool_definitions") or tools.get("definitions") or []
    if tool_definitions:
        files["tools.yaml"] = yaml.dump(
            {"tools": tool_definitions},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )

    if events:
        files["events.yaml"] = yaml.dump(
            {"events": events},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )

    sla_rules = rules.get("sla_rules") or []
    if sla_rules:
        files["sla-rules.yaml"] = yaml.dump(
            {"sla_rules": sla_rules},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        )

    if data_model:
        files["data-schema.json"] = json.dumps(data_model, ensure_ascii=False, indent=2)

    return files


def export_knowledge_kit_json(collected_data: dict[str, Any]) -> str:
    return json.dumps(export_knowledge_kit(collected_data), ensure_ascii=False, indent=2)
