from alphagent.agent.loop import default_collected_data
from alphagent.agent.tools import ToolExecutor
from alphagent.llm.types import ToolCall


VALID_PROCESS = {
    "process_id": "wf_expense",
    "process_name": "报销审批流程",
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


class TestToolExecutorExtended:
    def test_update_field_merges_basic_info(self):
        executor = ToolExecutor()
        data = default_collected_data()
        result = executor.execute(
            ToolCall(
                id="1",
                name="update_field",
                arguments={
                    "field_path": "basic_info",
                    "delta": {"workflow_name": "报销审批", "description": "员工报销"},
                },
            ),
            data,
        )
        assert result.payload["status"] == "success"
        assert result.collected_data["basic_info"]["workflow_name"] == "报销审批"
        assert result.collected_data["process_structure"]["process_name"] == "报销审批"

    def test_update_field_missing_delta(self):
        executor = ToolExecutor()
        result = executor.execute(
            ToolCall(id="1", name="update_field", arguments={"field_path": "basic_info"}),
            default_collected_data(),
        )
        assert result.payload["status"] == "error"

    def test_generate_document_all(self):
        executor = ToolExecutor()
        data = default_collected_data()
        data["process_structure"] = VALID_PROCESS.copy()
        data["roles"] = {"role_definitions": [{"role_id": "employee", "role_name": "员工"}]}
        result = executor.execute(
            ToolCall(id="1", name="generate_document", arguments={"document_type": "all"}),
            data,
        )
        assert result.payload["status"] == "success"
        assert "process.yaml" in result.payload["files"]
        assert "roles.yaml" in result.payload["files"]

    def test_generate_document_process_only(self):
        executor = ToolExecutor()
        data = default_collected_data()
        data["process_structure"] = VALID_PROCESS.copy()
        result = executor.execute(
            ToolCall(id="1", name="generate_document", arguments={"document_type": "process"}),
            data,
        )
        assert result.payload["status"] == "success"
        assert list(result.payload["files"]) == ["process.yaml"]

    def test_generate_document_unknown_type(self):
        executor = ToolExecutor()
        result = executor.execute(
            ToolCall(id="1", name="generate_document", arguments={"document_type": "unknown"}),
            default_collected_data(),
        )
        assert result.payload["status"] == "error"
