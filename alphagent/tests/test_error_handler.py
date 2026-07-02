from alphagent.validator.error_handler import ErrorHandler


class TestErrorHandler:
    def test_missing_field_follow_up(self):
        message = ErrorHandler.generate_follow_up(
            {
                "type": "schema_error",
                "field": "process_name",
                "message": "Field required",
            }
        )
        assert "process_name" in message or "缺少" in message

    def test_invalid_reference_follow_up(self):
        message = ErrorHandler.generate_follow_up(
            {
                "type": "invalid_reference",
                "field": "connections[*].to",
                "message": "连接终点 'act_x' 不存在",
                "details": {"reference": "act_x"},
            }
        )
        assert "act_x" in message

    def test_generate_follow_up_for_errors_skips_warnings(self):
        hint = ErrorHandler.generate_follow_up_for_errors(
            [{"type": "isolated_node", "severity": "warning", "message": "孤立节点"}]
        )
        assert hint is None
