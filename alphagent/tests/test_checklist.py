from alphagent.collector.checklist import CompletenessChecklist
from alphagent.agent.loop import default_collected_data


class TestCompletenessChecklist:
    def test_initial_all_pending(self):
        checklist = CompletenessChecklist.get_initial()
        pending = CompletenessChecklist.get_pending_fields(checklist)
        assert "basic_info.workflow_name" in pending
        assert "process_structure.activities" in pending

    def test_update_marks_completed(self):
        checklist = CompletenessChecklist.get_initial()
        updated = CompletenessChecklist.update(
            checklist, "basic_info.workflow_name", "completed", confidence=0.9
        )
        assert updated["basic_info"]["workflow_name"]["status"] == "completed"

    def test_from_collected_data_marks_filled_fields(self):
        data = default_collected_data()
        data["basic_info"] = {"workflow_name": "报销", "description": "desc"}
        data["process_structure"]["activities"] = [{"activity_id": "act_1"}]
        checklist = CompletenessChecklist.from_collected_data(data)
        assert checklist["basic_info"]["workflow_name"]["status"] == "completed"
        assert checklist["process_structure"]["activities"]["status"] == "completed"
        assert CompletenessChecklist.is_complete(checklist) is False
