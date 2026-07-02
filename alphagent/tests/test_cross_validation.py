from alphagent.validator.cross_validation import validate_cross_file
from alphagent.agent.loop import default_collected_data


class TestCrossValidation:
    def test_unknown_actor_is_error(self):
        data = default_collected_data()
        data["roles"] = {"role_definitions": [{"role_id": "employee", "role_name": "员工"}]}
        data["process_structure"] = {
            "process_id": "wf_test",
            "process_name": "测试",
            "activities": [
                {
                    "activity_id": "act_1",
                    "activity_name": "审批",
                    "activity_type": "user_task",
                    "actor": "manager",
                }
            ],
            "start_events": [],
            "end_events": [],
            "connections": [],
        }
        errors = validate_cross_file(data)
        assert any(e["type"] == "invalid_actor" for e in errors)

    def test_known_actor_passes(self):
        data = default_collected_data()
        data["roles"] = {
            "role_definitions": [
                {"role_id": "employee", "role_name": "员工"},
                {"role_id": "manager", "role_name": "主管"},
            ]
        }
        data["process_structure"] = {
            "activities": [
                {
                    "activity_id": "act_1",
                    "activity_name": "审批",
                    "activity_type": "user_task",
                    "actor": "manager",
                }
            ],
        }
        errors = validate_cross_file(data)
        assert errors == []


class TestValidationGateCollectedData:
    def test_validate_collected_data_merges_cross_errors(self):
        from alphagent.validator.schema import ValidationGate

        data = {
            "basic_info": {"workflow_id": "wf_test", "workflow_name": "测试"},
            "process_structure": {
                "process_id": "wf_test",
                "process_name": "测试",
                "activities": [
                    {
                        "activity_id": "act_1",
                        "activity_name": "审批",
                        "activity_type": "user_task",
                        "actor": "ghost",
                    }
                ],
                "start_events": [],
                "end_events": [],
                "connections": [],
            },
            "roles": {"role_definitions": [{"role_id": "employee", "role_name": "员工"}]},
        }
        result = ValidationGate().validate_collected_data(data)
        assert result["valid"] is False
        assert any(e["type"] == "invalid_actor" for e in result["errors"])
