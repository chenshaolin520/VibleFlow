from __future__ import annotations

from copy import deepcopy
from typing import Any


def normalize_collected_data(collected_data: dict[str, Any]) -> dict[str, Any]:
    """Sync basic_info fields into process_structure for validation and export."""
    data = deepcopy(collected_data)
    basic = data.get("basic_info") or {}
    process = data.setdefault("process_structure", {})

    if basic.get("workflow_id") and not process.get("process_id"):
        process["process_id"] = basic["workflow_id"]
    if basic.get("workflow_name") and not process.get("process_name"):
        process["process_name"] = basic["workflow_name"]
    if basic.get("description") and not process.get("description"):
        process["description"] = basic["description"]

    # Mirror back so basic_info stays in sync when only process_structure was written
    if process.get("process_id") and not basic.get("workflow_id"):
        basic["workflow_id"] = process["process_id"]
    if process.get("process_name") and not basic.get("workflow_name"):
        basic["workflow_name"] = process["process_name"]
    if process.get("description") and not basic.get("description"):
        basic["description"] = process["description"]

    data["basic_info"] = basic
    data["process_structure"] = process
    return data
