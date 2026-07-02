import pytest

from alphagent.agent.loop import CollaborativeDialogueAgent, default_collected_data
from alphagent.agent.tools import ToolExecutor, get_tool_definitions
from alphagent.llm.types import LLMResponse, Message, ToolCall, TokenUsage, message_to_dict
from alphagent.validator.schema import ValidationGate


class FakeLLMProvider:
    def __init__(self, responses: list[LLMResponse]):
        self.model = "fake/test-model"
        self.responses = responses
        self.calls: list[dict] = []

    def chat(self, *, system, messages, tools, max_tokens=4096):
        self.calls.append(
            {
                "system": system,
                "messages": messages,
                "tools": tools,
                "max_tokens": max_tokens,
            }
        )
        if not self.responses:
            raise RuntimeError("No fake responses left")
        return self.responses.pop(0)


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


class TestToolDefinitions:
    def test_get_tool_definitions(self):
        tools = get_tool_definitions()
        assert [tool.name for tool in tools] == [
            "write_field",
            "update_field",
            "validate_all",
            "generate_document",
        ]


class TestToolExecutor:
    def test_write_field_updates_data(self):
        executor = ToolExecutor()
        collected_data = default_collected_data()
        result = executor.execute(
            ToolCall(
                id="1",
                name="write_field",
                arguments={
                    "field_path": "basic_info.workflow_name",
                    "value": "报销审批流程",
                },
            ),
            collected_data,
        )
        assert result.payload["status"] == "success"
        assert result.collected_data["basic_info"]["workflow_name"] == "报销审批流程"

    def test_write_field_missing_field_path(self):
        executor = ToolExecutor()
        result = executor.execute(
            ToolCall(id="1", name="write_field", arguments={"value": "x"}),
            default_collected_data(),
        )
        assert result.payload["status"] == "error"
        assert result.collected_data is None

    def test_validate_all_returns_real_errors(self):
        executor = ToolExecutor()
        result = executor.execute(
            ToolCall(id="1", name="validate_all", arguments={}),
            default_collected_data(),
        )
        assert result.payload["valid"] is False
        assert result.payload["status"] == "error"
        assert result.payload["error_count"] > 0

    def test_validate_all_success(self):
        executor = ToolExecutor()
        collected_data = default_collected_data()
        collected_data["process_structure"] = VALID_PROCESS.copy()
        result = executor.execute(
            ToolCall(id="1", name="validate_all", arguments={}),
            collected_data,
        )
        assert result.payload["valid"] is True
        assert result.payload["status"] == "success"

    def test_unknown_tool(self):
        executor = ToolExecutor()
        result = executor.execute(
            ToolCall(id="1", name="unknown_tool", arguments={}),
            default_collected_data(),
        )
        assert result.payload["status"] == "error"
        assert "未知工具" in result.payload["message"]


class TestCollaborativeDialogueAgent:
    def test_default_collected_data_shape(self):
        data = default_collected_data()
        assert "basic_info" in data
        assert "roles" in data
        assert "tools" in data
        assert set(data["process_structure"]) == {
            "start_events",
            "end_events",
            "activities",
            "gateways",
            "connections",
        }

    def test_model_property(self):
        agent = CollaborativeDialogueAgent(FakeLLMProvider([LLMResponse(text="ok")]))
        assert agent.model == "fake/test-model"

    def test_from_config(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        agent = CollaborativeDialogueAgent.from_config(model="deepseek/deepseek-chat")
        assert agent.model == "deepseek-chat"

    def test_chat_with_tool_calls_then_reply(self):
        fake_llm = FakeLLMProvider(
            [
                LLMResponse(
                    text="我来记录流程名称。",
                    tool_calls=[
                        ToolCall(
                            id="call_1",
                            name="write_field",
                            arguments={
                                "field_path": "basic_info.workflow_name",
                                "value": "报销审批流程",
                                "source": "用户直接描述",
                            },
                        )
                    ],
                    usage=TokenUsage(input_tokens=10, output_tokens=5),
                ),
                LLMResponse(
                    text="已记录流程名称，请继续描述流程步骤。",
                    usage=TokenUsage(input_tokens=12, output_tokens=8),
                ),
            ]
        )
        agent = CollaborativeDialogueAgent(fake_llm)
        result = agent.chat(
            conversation_id="test",
            user_message="我需要一个报销审批流程",
        )

        assert result["agent_message"] == "已记录流程名称，请继续描述流程步骤。"
        assert result["collected_data"]["basic_info"]["workflow_name"] == "报销审批流程"
        assert result["model"] == "fake/test-model"
        assert result["usage"]["input_tokens"] == 12
        assert len(fake_llm.calls) == 2
        assert fake_llm.calls[0]["system"]

    def test_chat_resumes_existing_messages(self):
        fake_llm = FakeLLMProvider([LLMResponse(text="继续")])
        agent = CollaborativeDialogueAgent(fake_llm)
        existing_messages = [
            message_to_dict(Message(role="user", content="上一轮")),
            message_to_dict(Message(role="assistant", content="好的")),
        ]

        result = agent.chat(
            conversation_id="test",
            user_message="补充审批规则",
            collected_data=default_collected_data(),
            messages=existing_messages,
        )

        assert result["agent_message"] == "继续"
        assert len(result["messages"]) == 4

    def test_chat_validate_all_tool_result_in_history(self):
        fake_llm = FakeLLMProvider(
            [
                LLMResponse(
                    tool_calls=[ToolCall(id="call_1", name="validate_all", arguments={})],
                ),
                LLMResponse(text="当前流程还不完整。"),
            ]
        )
        agent = CollaborativeDialogueAgent(fake_llm)
        result = agent.chat(conversation_id="test", user_message="帮我验证")

        tool_result_message = result["messages"][-2]
        assert tool_result_message["role"] == "user"
        assert tool_result_message["tool_results"][0]["content"]

    def test_chat_exceeds_max_tool_rounds(self):
        fake_llm = FakeLLMProvider(
            [LLMResponse(tool_calls=[ToolCall(id="call_1", name="validate_all", arguments={})])] * 3
        )
        agent = CollaborativeDialogueAgent(fake_llm, max_tool_rounds=2)

        with pytest.raises(RuntimeError, match="max tool rounds"):
            agent.chat(conversation_id="test", user_message="循环")
