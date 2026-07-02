from alphagent.validator.schema import ValidationGate


class TestValidationWarnings:
    def test_warnings_do_not_block_valid(self):
        validator = ValidationGate()
        data = {
            "process_id": "wf_test",
            "process_name": "测试流程",
            "start_events": [{"event_id": "event_start", "event_type": "message"}],
            "end_events": [{"event_id": "event_end", "event_type": "message"}],
            "activities": [
                {
                    "activity_id": "act_a",
                    "activity_name": "A",
                    "activity_type": "user_task",
                    "actor": "employee",
                },
                {
                    "activity_id": "act_b",
                    "activity_name": "B",
                    "activity_type": "user_task",
                    "actor": "employee",
                },
            ],
            "gateways": [
                {
                    "gateway_id": "gw_1",
                    "gateway_type": "exclusive",
                    "name": "分支",
                    "decisions": [
                        {"condition": "amount > 1000", "target": "act_b"},
                        {"condition": "amount <= 1000", "target": "act_a"},
                    ],
                }
            ],
            "connections": [
                {"from": "event_start", "to": "act_a"},
                {"from": "act_a", "to": "event_end"},
                {"from": "act_b", "to": "event_end"},
            ],
        }
        result = validator.validate(data)
        assert result["warning_count"] >= 0
        blocking = [e for e in result["errors"] if e.get("severity", "error") == "error"]
        assert result["valid"] == (len(blocking) == 0)
