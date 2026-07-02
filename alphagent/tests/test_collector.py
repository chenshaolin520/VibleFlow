from alphagent.collector.updater import DataUpdater


class TestDataUpdater:
    def test_update_basic_info(self):
        updater = DataUpdater()
        data = {"basic_info": {}}

        result = updater.update(data, "basic_info.workflow_name", "报销审批流程")

        assert result["basic_info"]["workflow_name"] == "报销审批流程"

    def test_update_top_level_field(self):
        updater = DataUpdater()
        data = {}
        result = updater.update(data, "metadata", {"version": 1})
        assert result["metadata"]["version"] == 1

    def test_update_activity(self):
        updater = DataUpdater()
        data = {"process_structure": {"activities": []}}

        activity = {
            "activity_id": "act_submit",
            "activity_name": "提交报销单",
            "activity_type": "user_task",
            "actor": "employee",
        }

        result = updater.update(data, "process_structure.activities", activity)

        assert len(result["process_structure"]["activities"]) == 1
        assert result["process_structure"]["activities"][0]["activity_name"] == "提交报销单"

    def test_update_existing_activity(self):
        updater = DataUpdater()
        data = {
            "process_structure": {
                "activities": [
                    {"activity_id": "act_submit", "activity_name": "旧名称"}
                ]
            }
        }

        activity = {
            "activity_id": "act_submit",
            "activity_name": "新名称",
            "activity_type": "user_task",
            "actor": "employee",
        }

        result = updater.update(data, "process_structure.activities", activity)

        assert len(result["process_structure"]["activities"]) == 1
        assert result["process_structure"]["activities"][0]["activity_name"] == "新名称"

    def test_update_list_extend(self):
        updater = DataUpdater()
        data = {"process_structure": {"connections": [{"from": "a", "to": "b"}]}}
        result = updater.update(
            data,
            "process_structure.connections",
            [{"from": "b", "to": "c"}],
        )
        assert len(result["process_structure"]["connections"]) == 2

    def test_update_three_level_path(self):
        updater = DataUpdater()
        data = {"process_structure": {"meta": {}}}
        result = updater.update(data, "process_structure.meta.owner", "finance")
        assert result["process_structure"]["meta"]["owner"] == "finance"

    def test_update_delta_merges_dict(self):
        updater = DataUpdater()
        data = {"basic_info": {"workflow_name": "旧名称"}}
        result = updater.update_delta(data, "basic_info", {"description": "新描述"})
        assert result["basic_info"]["workflow_name"] == "旧名称"
        assert result["basic_info"]["description"] == "新描述"
