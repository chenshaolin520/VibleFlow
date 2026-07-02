from unittest.mock import MagicMock, patch

import httpx
import pytest

from alphagent.cli.client import AlphaAgentClient
from alphagent.cli.main import main


@pytest.fixture
def mock_response():
    def _make(json_data, status_code=200):
        response = MagicMock(spec=httpx.Response)
        response.status_code = status_code
        response.json.return_value = json_data
        response.raise_for_status = MagicMock()
        if status_code >= 400:
            response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "error",
                request=MagicMock(),
                response=response,
            )
        return response

    return _make


def test_client_health(mock_response):
    client = AlphaAgentClient(base_url="http://testserver")

    with patch("alphagent.cli.client.httpx.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.request.return_value = mock_response({"message": "ok", "default_model": "deepseek/deepseek-v4-pro"})

        result = client.health()

        assert result["message"] == "ok"
        mock_client.request.assert_called_once_with("GET", "/api/health")


def test_client_chat(mock_response):
    client = AlphaAgentClient(base_url="http://testserver")

    with patch("alphagent.cli.client.httpx.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.request.return_value = mock_response(
            {
                "conversation_id": "conv-1",
                "agent_message": "你好",
                "collected_data": {},
                "is_valid": False,
                "validation_errors": [],
                "model": "deepseek-v4-pro",
            }
        )

        result = client.chat("conv-1", "你好", model="deepseek/deepseek-v4-pro")

        assert result["agent_message"] == "你好"
        mock_client.request.assert_called_once_with(
            "POST",
            "/api/chat",
            json={
                "conversation_id": "conv-1",
                "user_message": "你好",
                "model": "deepseek/deepseek-v4-pro",
            },
        )


def test_cli_status_success(mock_response):
    with patch("alphagent.cli.main.AlphaAgentClient") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.base_url = "http://127.0.0.1:8000"
        mock_client.health.return_value = {"default_model": "deepseek/deepseek-v4-pro"}

        exit_code = main(["status"])

    assert exit_code == 0


def test_cli_status_failure():
    with patch("alphagent.cli.main.AlphaAgentClient") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.base_url = "http://127.0.0.1:8000"
        mock_client.health.side_effect = httpx.ConnectError("connection refused")

        exit_code = main(["status"])

    assert exit_code == 1


def test_cli_send(mock_response):
    with patch("alphagent.cli.main.AlphaAgentClient") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.chat.return_value = {"agent_message": "请描述流程名称"}

        exit_code = main(["send", "我想梳理报销流程", "--conversation-id", "conv-send"])

    assert exit_code == 0
    mock_client.chat.assert_called_once_with(
        "conv-send",
        "我想梳理报销流程",
        model=None,
    )
