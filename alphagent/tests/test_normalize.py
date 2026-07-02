from alphagent.collector.normalize import normalize_collected_data
from alphagent.agent.loop import default_collected_data


class TestNormalizeCollectedData:
    def test_syncs_workflow_name_to_process_name(self):
        data = default_collected_data()
        data["basic_info"] = {"workflow_name": "报销审批流程", "workflow_id": "wf_expense"}
        result = normalize_collected_data(data)
        assert result["process_structure"]["process_name"] == "报销审批流程"
        assert result["process_structure"]["process_id"] == "wf_expense"

    def test_syncs_description(self):
        data = default_collected_data()
        data["basic_info"] = {"description": "员工报销审批"}
        result = normalize_collected_data(data)
        assert result["process_structure"]["description"] == "员工报销审批"

    def test_process_structure_takes_precedence_when_set(self):
        data = default_collected_data()
        data["basic_info"] = {"workflow_name": "旧名称"}
        data["process_structure"]["process_name"] = "已有名称"
        result = normalize_collected_data(data)
        assert result["process_structure"]["process_name"] == "已有名称"
