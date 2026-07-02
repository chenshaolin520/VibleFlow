from __future__ import annotations

from copy import deepcopy
from typing import Any


def _connect(from_id: str, to_id: str, condition: str | None = None) -> dict[str, Any]:
    conn: dict[str, Any] = {"from": from_id, "to": to_id}
    if condition:
        conn["condition"] = condition
    return conn


class GraphTransformer:
    @classmethod
    def delete_activity(cls, collected_data: dict[str, Any], activity_id: str) -> dict[str, Any]:
        data = deepcopy(collected_data)
        process = data.setdefault("process_structure", {})
        activities = process.get("activities", [])
        connections = process.get("connections", [])

        outgoing = [c for c in connections if c.get("from") == activity_id]
        incoming = [c for c in connections if c.get("to") == activity_id]
        remaining = [c for c in connections if c.get("from") != activity_id and c.get("to") != activity_id]

        for inc in incoming:
            for out in outgoing:
                remaining.append(
                    _connect(inc.get("from"), out.get("to"), out.get("condition"))
                )

        process["activities"] = [a for a in activities if a.get("activity_id") != activity_id]
        process["connections"] = remaining
        data["process_structure"] = process
        return data

    @classmethod
    def insert_activity(
        cls,
        collected_data: dict[str, Any],
        activity: dict[str, Any],
        after_activity_id: str,
    ) -> dict[str, Any]:
        data = deepcopy(collected_data)
        process = data.setdefault("process_structure", {})
        activities = process.get("activities", [])
        connections = list(process.get("connections", []))

        insert_index = len(activities)
        for index, act in enumerate(activities):
            if act.get("activity_id") == after_activity_id:
                insert_index = index + 1
                break

        activities.insert(insert_index, activity)
        new_id = activity.get("activity_id")
        updated_connections: list[dict[str, Any]] = []

        for conn in connections:
            if conn.get("from") == after_activity_id:
                updated_connections.append(
                    _connect(new_id, conn.get("to"), conn.get("condition"))
                )
            else:
                updated_connections.append(conn)

        updated_connections.append(_connect(after_activity_id, new_id))
        process["activities"] = activities
        process["connections"] = updated_connections
        data["process_structure"] = process
        return data
