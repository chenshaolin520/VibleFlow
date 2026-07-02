from __future__ import annotations

from typing import Any


def _label(node_id: str, process: dict[str, Any]) -> str:
    for activity in process.get("activities", []):
        if activity.get("activity_id") == node_id:
            return activity.get("activity_name") or node_id
    for event in process.get("start_events", []) + process.get("end_events", []):
        if event.get("event_id") == node_id:
            return event.get("event_id", node_id)
    for gateway in process.get("gateways", []):
        if gateway.get("gateway_id") == node_id:
            return gateway.get("name") or node_id
    return node_id


def to_mermaid(process: dict[str, Any]) -> str:
    lines = ["flowchart TD"]
    seen: set[str] = set()

    for activity in process.get("activities", []):
        node_id = activity.get("activity_id")
        if not node_id or node_id in seen:
            continue
        seen.add(node_id)
        label = _label(node_id, process).replace('"', "'")
        lines.append(f'  {node_id}["{label}"]')

    for event in process.get("start_events", []):
        node_id = event.get("event_id")
        if not node_id or node_id in seen:
            continue
        seen.add(node_id)
        lines.append(f'  {node_id}(("{node_id}"))')

    for event in process.get("end_events", []):
        node_id = event.get("event_id")
        if not node_id or node_id in seen:
            continue
        seen.add(node_id)
        lines.append(f'  {node_id}(("{node_id}"))')

    for gateway in process.get("gateways", []):
        node_id = gateway.get("gateway_id")
        if not node_id or node_id in seen:
            continue
        seen.add(node_id)
        label = _label(node_id, process).replace('"', "'")
        lines.append(f'  {node_id}{{{label}}}')

    for conn in process.get("connections", []):
        src = conn.get("from")
        dst = conn.get("to")
        if not src or not dst:
            continue
        if src not in seen:
            lines.append(f"  {src}[{src}]")
            seen.add(src)
        if dst not in seen:
            lines.append(f"  {dst}[{dst}]")
            seen.add(dst)
        condition = conn.get("condition")
        if condition:
            lines.append(f"  {src} -->|{condition}| {dst}")
        else:
            lines.append(f"  {src} --> {dst}")

    return "\n".join(lines) if len(lines) > 1 else "flowchart TD\n  empty[暂无流程结构]"
