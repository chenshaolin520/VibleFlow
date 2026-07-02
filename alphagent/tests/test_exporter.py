from alphagent.exporter.knowledge_kit import export_knowledge_kit
from alphagent.agent.loop import default_collected_data


VALID_PROCESS = {
    "process_id": "wf_expense",
    "process_name": "报销审批流程",
    "description": "员工报销",
    "start_events": [{"event_id": "event_start", "event_type": "message"}],
    "end_events": [{"event_id": "event_end", "event_type": "message"}],
    "activities": [
        {
            "activity_id": "act_submit",
            "activity_name": "提交",
            "activity_type": "user_task",
            "actor": "employee",
        }
    ],
    "connections": [
        {"from": "event_start", "to": "act_submit"},
        {"from": "act_submit", "to": "event_end"},
    ],
}


class TestKnowledgeKitExport:
    def test_export_process_yaml(self):
        data = default_collected_data()
        data["process_structure"] = VALID_PROCESS.copy()
        kit = export_knowledge_kit(data)
        assert "process.yaml" in kit
        assert "process_id: wf_expense" in kit["process.yaml"]
        assert "process_name: 报销审批流程" in kit["process.yaml"]

    def test_export_roles_and_tools(self):
        data = default_collected_data()
        data["process_structure"] = VALID_PROCESS.copy()
        data["roles"] = {
            "role_definitions": [
                {"role_id": "employee", "role_name": "员工"},
                {"role_id": "manager", "role_name": "主管"},
            ]
        }
        data["tools"] = {
            "tool_definitions": [
                {"tool_id": "notify", "tool_name": "发送通知", "development_status": "pending"},
            ]
        }
        kit = export_knowledge_kit(data)
        assert "roles.yaml" in kit
        assert "tools.yaml" in kit
        assert "employee" in kit["roles.yaml"]
        assert "notify" in kit["tools.yaml"]
