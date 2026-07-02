from alphagent.prompts import (
    DEFAULT_SYSTEM_PROMPT_FILE,
    get_system_prompt,
    load_system_prompt,
    reload_system_prompt,
)
from alphagent.store.memory_store import MemoryStore
from alphagent.validator.schema import (
    ValidationGate,
    validate_consistency,
    validate_schema,
    validate_static_analysis,
)


class TestPrompts:
    def test_load_system_prompt(self):
        prompt = load_system_prompt()
        assert "业务流程分析师" in prompt
        assert "write_field" in prompt
        assert "硬性约束" in prompt

    def test_get_system_prompt_cached(self):
        assert get_system_prompt() == get_system_prompt()

    def test_reload_system_prompt(self, tmp_path):
        prompt_file = tmp_path / "prompt.md"
        prompt_file.write_text("测试提示词", encoding="utf-8")
        reloaded = reload_system_prompt(prompt_file)
        assert reloaded == "测试提示词"
        assert get_system_prompt() == "测试提示词"
        reload_system_prompt(DEFAULT_SYSTEM_PROMPT_FILE)


class TestMemoryStore:
    def test_save_load_update(self):
        store = MemoryStore()
        store.save("conv-1", {"collected_data": {"basic_info": {}}})
        store.save("conv-1", {"messages": []})

        state = store.load("conv-1")
        assert "collected_data" in state
        assert "messages" in state

    def test_delete_and_list(self):
        store = MemoryStore()
        store.save("conv-1", {"messages": []})
        store.save("conv-2", {"messages": []})

        assert store.get_conversation_count() == 2
        assert set(store.list_conversations()) == {"conv-1", "conv-2"}

        store.delete("conv-1")
        assert store.get_conversation_count() == 1
        assert store.load("conv-1") == {}


class TestValidation:
    def test_validate_schema_success(self):
        data = {
            "process_id": "wf_expense",
            "process_name": "报销审批流程",
            "activities": [
                {
                    "activity_id": "act_submit",
                    "activity_name": "提交报销单",
                    "activity_type": "user_task",
                    "actor": "employee",
                }
            ],
            "connections": [],
        }

        spec, errors = validate_schema(data)
        assert spec is not None
        assert errors is None

    def test_validate_schema_missing_required(self):
        data = {
            "process_id": "wf_expense",
            "activities": [],
        }

        spec, errors = validate_schema(data)
        assert spec is None
        assert errors is not None
        assert len(errors) > 0

    def test_validate_consistency_success(self):
        data = {
            "activities": [
                {"activity_id": "act_submit"},
                {"activity_id": "act_approve"},
            ],
            "connections": [
                {"from": "act_submit", "to": "act_approve"},
            ],
        }

        errors = validate_consistency(data)
        assert len(errors) == 0

    def test_validate_consistency_invalid_reference(self):
        data = {
            "activities": [
                {"activity_id": "act_submit"},
            ],
            "connections": [
                {"from": "act_submit", "to": "act_nonexistent"},
            ],
        }

        errors = validate_consistency(data)
        assert len(errors) > 0
        assert any(error["type"] == "invalid_reference" for error in errors)

    def test_validate_consistency_duplicate_activity_id(self):
        data = {
            "activities": [
                {"activity_id": "act_submit"},
                {"activity_id": "act_submit"},
            ],
            "connections": [],
        }
        errors = validate_consistency(data)
        assert any(error["type"] == "duplicate_id" for error in errors)

    def test_validate_static_analysis_unreachable_end(self):
        data = {
            "start_events": [{"event_id": "event_start"}],
            "end_events": [{"event_id": "event_end"}],
            "activities": [{"activity_id": "act_submit"}],
            "connections": [],
        }
        result = validate_static_analysis(data)
        assert result["valid"] is False
        assert any(error["type"] == "unreachable_node" for error in result["errors"])

    def test_validation_gate_full(self):
        validator = ValidationGate()

        data = {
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
                },
                {
                    "activity_id": "act_approve",
                    "activity_name": "审批",
                    "activity_type": "user_task",
                    "actor": "manager",
                },
            ],
            "connections": [
                {"from": "event_start", "to": "act_submit"},
                {"from": "act_submit", "to": "act_approve"},
                {"from": "act_approve", "to": "event_end"},
            ],
        }

        result = validator.validate(data)
        assert result["valid"] is True
        assert result["error_count"] == 0

    def test_validation_gate_error_summary(self):
        validator = ValidationGate()
        result = validator.validate({"activities": []})
        assert result["valid"] is False
        assert result["error_summary"]["schema_error"] > 0
