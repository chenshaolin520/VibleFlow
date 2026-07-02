from __future__ import annotations


class ErrorHandler:
    ERROR_TEMPLATES: dict[str, str] = {
        "missing_field": "我注意到还缺少「{field}」相关信息，请补充描述一下？",
        "invalid_reference": "连接或引用中的「{reference}」目前找不到对应节点，请确认正确的 ID？",
        "duplicate_id": "发现有重复的 ID，请确认哪些需要保留？",
        "schema_error": "「{field}」还需要补充：{message}",
        "unreachable_node": "流程中有结束节点还无法到达，请检查一下连接关系是否正确？",
        "isolated_node": "有节点尚未连接到流程中，请补充前后步骤。",
        "potential_cycle": "流程可能存在循环，请确认分支和回退逻辑是否正确。",
    }

    @classmethod
    def generate_follow_up(cls, error: dict) -> str:
        error_type = error.get("type", "unknown")
        template = cls.ERROR_TEMPLATES.get(error_type)

        details = dict(error.get("details") or {})
        details.setdefault("field", error.get("field", ""))
        details.setdefault("message", error.get("message", ""))
        details.setdefault("reference", details.get("reference", ""))

        if template:
            try:
                return template.format(**details)
            except KeyError:
                pass

        return f"我发现一个问题：{error.get('message', '未知错误')}，请您确认一下？"

    @classmethod
    def generate_follow_up_for_errors(cls, errors: list[dict]) -> str | None:
        blocking = [e for e in errors if e.get("severity", "error") == "error"]
        if not blocking:
            return None
        return cls.generate_follow_up(blocking[0])
