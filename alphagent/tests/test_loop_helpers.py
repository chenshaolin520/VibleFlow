from alphagent.agent.loop import (
    build_system_prompt,
    default_collected_data,
    finalize_chat_result,
)


class TestLoopHelpers:
    def test_build_system_prompt_includes_checklist(self):
        data = default_collected_data()
        data["basic_info"] = {"workflow_name": "报销"}
        prompt = build_system_prompt(data)
        assert "完整性清单" in prompt
        assert "业务流程分析师" in prompt

    def test_finalize_chat_result_normalizes_and_validates(self):
        data = default_collected_data()
        data["basic_info"] = {"workflow_name": "报销", "workflow_id": "wf_expense"}
        result = finalize_chat_result(
            data,
            agent_message="好的",
            messages=[],
            model="fake/model",
            usage={"input_tokens": 1, "output_tokens": 2},
        )
        assert result["collected_data"]["process_structure"]["process_name"] == "报销"
        assert "checklist" in result
        assert result["is_complete"] is False
        assert result["is_valid"] is True
