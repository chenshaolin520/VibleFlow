from alphagent.agent.loop import CollaborativeDialogueAgent
from alphagent.llm.types import LLMResponse, ToolCall
from tests.test_agent import FakeLLMProvider


def test_expense_approval_e2e_collects_valid_process():
    fake_llm = FakeLLMProvider(
        [
            LLMResponse(
                text="记录流程名称。",
                tool_calls=[
                    ToolCall(
                        id="c1",
                        name="write_field",
                        arguments={
                            "field_path": "basic_info.workflow_name",
                            "value": "报销审批流程",
                            "source": "用户直接描述",
                        },
                    ),
                    ToolCall(
                        id="c2",
                        name="write_field",
                        arguments={
                            "field_path": "basic_info.workflow_id",
                            "value": "wf_expense_approval",
                            "source": "用户直接描述",
                        },
                    ),
                ],
            ),
            LLMResponse(text="已记录流程名称，请继续描述步骤。"),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="c3",
                        name="write_field",
                        arguments={
                            "field_path": "process_structure.start_events",
                            "value": {"event_id": "event_start", "event_type": "message"},
                        },
                    ),
                    ToolCall(
                        id="c4",
                        name="write_field",
                        arguments={
                            "field_path": "process_structure.end_events",
                            "value": {"event_id": "event_end", "event_type": "message"},
                        },
                    ),
                    ToolCall(
                        id="c5",
                        name="write_field",
                        arguments={
                            "field_path": "process_structure.activities",
                            "value": {
                                "activity_id": "act_submit",
                                "activity_name": "提交报销",
                                "activity_type": "user_task",
                                "actor": "employee",
                            },
                        },
                    ),
                    ToolCall(
                        id="c6",
                        name="write_field",
                        arguments={
                            "field_path": "process_structure.activities",
                            "value": {
                                "activity_id": "act_approve",
                                "activity_name": "主管审批",
                                "activity_type": "user_task",
                                "actor": "manager",
                            },
                        },
                    ),
                    ToolCall(
                        id="c7",
                        name="write_field",
                        arguments={
                            "field_path": "process_structure.connections",
                            "value": [
                                {"from": "event_start", "to": "act_submit"},
                                {"from": "act_submit", "to": "act_approve"},
                                {"from": "act_approve", "to": "event_end"},
                            ],
                        },
                    ),
                    ToolCall(
                        id="c8",
                        name="write_field",
                        arguments={
                            "field_path": "roles.role_definitions",
                            "value": [
                                {"role_id": "employee", "role_name": "员工"},
                                {"role_id": "manager", "role_name": "主管"},
                            ],
                        },
                    ),
                ],
            ),
            LLMResponse(text="流程结构已记录，请确认是否完整。"),
        ]
    )

    agent = CollaborativeDialogueAgent(fake_llm)
    r1 = agent.chat("expense-e2e", "我需要一个报销审批流程")
    assert r1["collected_data"]["basic_info"]["workflow_name"] == "报销审批流程"

    r2 = agent.chat(
        "expense-e2e",
        "员工提交后主管审批",
        collected_data=r1["collected_data"],
        messages=r1["messages"],
    )
    assert len(r2["collected_data"]["process_structure"]["activities"]) == 2
    assert r2["is_valid"] is True
    assert r2["collected_data"]["process_structure"]["process_id"] == "wf_expense_approval"
