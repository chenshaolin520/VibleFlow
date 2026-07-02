from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from alphagent.agent.loop import default_collected_data
from alphagent.api.app import app
from alphagent.store.memory_store import MemoryStore


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def memory_store():
    store = MemoryStore()
    with patch("alphagent.api.app.store", store):
        yield store


def test_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "AlphaAgent" in response.text


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["message"] == "AlphaAgent API is running"


@patch("alphagent.api.app.get_agent")
def test_chat_endpoint(mock_get_agent, client, memory_store):
    del memory_store
    mock_get_agent.return_value.chat.return_value = {
        "agent_message": "请继续描述流程。",
        "collected_data": default_collected_data(),
        "messages": [],
        "model": "fake/test-model",
        "usage": {"input_tokens": 1, "output_tokens": 2},
        "checklist": {},
        "is_complete": False,
        "is_valid": False,
        "validation_result": {"valid": False, "errors": [{"field": "process_name", "message": "Field required", "severity": "error"}]},
    }

    response = client.post(
        "/api/chat",
        json={
            "conversation_id": "conv-api-1",
            "user_message": "我需要一个报销审批流程",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["agent_message"] == "请继续描述流程。"
    assert body["model"] == "fake/test-model"
    assert body["is_valid"] is False
    assert body["is_complete"] is False
    assert body["follow_up_hint"] is not None


def test_validate_endpoint(client, memory_store):
    memory_store.save(
        "conv-api-2",
        {
            "collected_data": default_collected_data(),
        },
    )

    response = client.post("/api/validate", json={"conversation_id": "conv-api-2"})

    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["error_count"] > 0


def test_get_missing_conversation(client, memory_store):
    del memory_store
    response = client.get("/api/conversation/not-found")
    assert response.status_code == 404


def test_export_endpoint(client, memory_store):
    memory_store.save(
        "conv-export",
        {
            "collected_data": {
                "basic_info": {"workflow_name": "报销", "workflow_id": "wf_expense"},
                "process_structure": {
                    "process_id": "wf_expense",
                    "process_name": "报销",
                    "start_events": [{"event_id": "event_start", "event_type": "message"}],
                    "end_events": [{"event_id": "event_end", "event_type": "message"}],
                    "activities": [
                        {
                            "activity_id": "act_submit",
                            "activity_name": "提交",
                            "activity_type": "user_task",
                            "actor": "employee",
                        }
                    ],
                    "connections": [
                        {"from": "event_start", "to": "act_submit"},
                        {"from": "act_submit", "to": "event_end"},
                    ],
                },
            }
        },
    )

    response = client.get("/api/export/conv-export")
    assert response.status_code == 200
    body = response.json()
    assert "process.yaml" in body["files"]


def test_export_missing_conversation(client, memory_store):
    del memory_store
    response = client.get("/api/export/not-found")
    assert response.status_code == 404


def test_conversation_crud(client, memory_store):
    memory_store.save("conv-api-3", {"messages": []})

    list_response = client.get("/api/conversations")
    assert list_response.status_code == 200
    assert "conv-api-3" in list_response.json()["conversations"]

    get_response = client.get("/api/conversation/conv-api-3")
    assert get_response.status_code == 200

    delete_response = client.delete("/api/conversation/conv-api-3")
    assert delete_response.status_code == 200
    assert client.get("/api/conversation/conv-api-3").status_code == 404
