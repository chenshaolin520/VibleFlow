import json
import textwrap
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from alphagent.llm.config import (
    ProviderConfig,
    default_config_path,
    load_models_config,
    parse_model_ref,
)
from alphagent.llm.factory import create_llm_provider, get_models_config
from alphagent.llm.types import (
    LLMResponse,
    Message,
    ToolCall,
    ToolDefinition,
    ToolResult,
    message_from_dict,
    message_to_dict,
    tool_result_payload,
)


class TestLLMTypes:
    def test_llm_response_has_tool_calls(self):
        empty = LLMResponse()
        assert empty.has_tool_calls is False

        with_tools = LLMResponse(tool_calls=[ToolCall(id="1", name="write_field", arguments={})])
        assert with_tools.has_tool_calls is True

    def test_message_round_trip_with_tool_results(self):
        message = Message(
            role="user",
            tool_results=[ToolResult(tool_call_id="call_1", content='{"status": "success"}')],
        )
        restored = message_from_dict(message_to_dict(message))
        assert restored.tool_results[0].tool_call_id == "call_1"

    def test_tool_result_payload(self):
        payload = tool_result_payload({"status": "success", "valid": True})
        assert json.loads(payload)["valid"] is True


class TestModelsConfig:
    def test_parse_model_ref(self):
        provider, model = parse_model_ref("deepseek/deepseek-chat")
        assert provider == "deepseek"
        assert model == "deepseek-chat"

    def test_parse_model_ref_invalid(self):
        with pytest.raises(ValueError, match="Invalid model reference"):
            parse_model_ref("invalid-model")

    def test_default_config_path_exists(self):
        assert default_config_path().exists()

    def test_load_models_config(self):
        config = load_models_config()
        assert config.default_model == "deepseek/deepseek-v4-pro"
        assert "deepseek" in config.providers

    def test_load_models_config_missing_file(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            load_models_config(tmp_path / "missing.yaml")

    def test_provider_resolve_api_key_from_env(self, monkeypatch):
        monkeypatch.setenv("TEST_PROVIDER_KEY", "secret")
        provider = ProviderConfig(type="openai_compatible", api_key=None, api_key_env="TEST_PROVIDER_KEY")
        assert provider.resolve_api_key() == "secret"

    def test_provider_resolve_api_key_missing_env(self):
        provider = ProviderConfig(type="anthropic", api_key=None, api_key_env="MISSING_ENV_VAR")
        with pytest.raises(ValueError, match="Environment variable not set"):
            provider.resolve_api_key()

    def test_get_models_config(self):
        config = get_models_config()
        assert config.default_model


class TestLLMFactory:
    def test_create_deepseek_provider(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        provider = create_llm_provider("deepseek/deepseek-chat")
        assert provider.model == "deepseek-chat"

    def test_create_anthropic_provider(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        provider = create_llm_provider("anthropic/claude-3-5-sonnet-20241022")
        assert provider.model == "claude-3-5-sonnet-20241022"

    def test_create_unknown_provider(self, tmp_path: Path, monkeypatch):
        config_file = tmp_path / "models.yaml"
        config_file.write_text(
            textwrap.dedent(
                """
                default: unknown/model-a
                providers:
                  unknown:
                    type: anthropic
                    api_key_env: ANTHROPIC_API_KEY
                    models:
                      - model-a
                """
            ).strip(),
            encoding="utf-8",
        )
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        with pytest.raises(ValueError, match="Unknown provider"):
            create_llm_provider("missing/model-a", config_file)

    def test_create_unsupported_provider_type(self, tmp_path: Path):
        config_file = tmp_path / "models.yaml"
        config_file.write_text(
            textwrap.dedent(
                """
                default: custom/model-a
                providers:
                  custom:
                    type: unsupported
                    api_key: inline-key
                    models:
                      - model-a
                """
            ).strip(),
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="Unsupported provider type"):
            create_llm_provider("custom/model-a", config_file)

    def test_create_invalid_model_for_provider(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        with pytest.raises(ValueError, match="not configured"):
            create_llm_provider("deepseek/not-exists")


class TestAnthropicProvider:
    def test_to_anthropic_messages_and_tools(self):
        from alphagent.llm.anthropic_provider import AnthropicProvider

        tools = [
            ToolDefinition(
                name="write_field",
                description="写入字段",
                input_schema={"type": "object", "properties": {}},
            )
        ]
        messages = [
            Message(role="user", content="你好"),
            Message(
                role="assistant",
                content="正在写入",
                tool_calls=[ToolCall(id="call_1", name="write_field", arguments={"field_path": "basic_info.workflow_name"})],
            ),
            Message(
                role="user",
                tool_results=[ToolResult(tool_call_id="call_1", content='{"status":"success"}')],
            ),
        ]

        converted_tools = [AnthropicProvider._to_anthropic_tool(tool) for tool in tools]
        converted_messages = AnthropicProvider._to_anthropic_messages(messages)

        assert converted_tools[0]["name"] == "write_field"
        assert converted_messages[0]["role"] == "user"
        assert converted_messages[1]["content"][1]["type"] == "tool_use"
        assert converted_messages[2]["content"][0]["type"] == "tool_result"

    def test_chat_parses_text_and_tool_calls(self):
        from types import SimpleNamespace

        from alphagent.llm.anthropic_provider import AnthropicProvider

        mock_block_text = SimpleNamespace(type="text", text="好的")
        mock_block_tool = SimpleNamespace(
            type="tool_use",
            id="call_1",
            name="write_field",
            input={"field_path": "basic_info.workflow_name", "value": "报销"},
        )
        mock_response = SimpleNamespace(
            content=[mock_block_text, mock_block_tool],
            stop_reason="tool_use",
            usage=SimpleNamespace(input_tokens=10, output_tokens=5),
        )

        with patch("alphagent.llm.anthropic_provider.anthropic.Anthropic") as mock_client_cls:
            mock_client_cls.return_value.messages.create.return_value = mock_response
            provider = AnthropicProvider(api_key="test-key", model="claude-test")
            response = provider.chat(system="system", messages=[], tools=[])

        assert response.text == "好的"
        assert response.tool_calls[0].name == "write_field"
        assert response.usage.input_tokens == 10


class TestOpenAICompatProvider:
    def test_to_openai_messages_and_tools(self):
        from alphagent.llm.openai_compat_provider import OpenAICompatProvider

        tools = [
            ToolDefinition(
                name="validate_all",
                description="验证",
                input_schema={"type": "object", "properties": {}},
            )
        ]
        messages = [
            Message(role="user", content="请验证"),
            Message(
                role="assistant",
                tool_calls=[ToolCall(id="call_2", name="validate_all", arguments={})],
            ),
            Message(
                role="user",
                tool_results=[ToolResult(tool_call_id="call_2", content='{"valid": false}')],
            ),
        ]

        converted_tools = [OpenAICompatProvider._to_openai_tool(tool) for tool in tools]
        converted_messages = OpenAICompatProvider._to_openai_messages(messages)

        assert converted_tools[0]["function"]["name"] == "validate_all"
        assert converted_messages[0]["role"] == "user"
        assert converted_messages[1]["tool_calls"][0]["function"]["name"] == "validate_all"
        assert converted_messages[2]["role"] == "tool"

    def test_chat_parses_tool_call_arguments(self):
        from alphagent.llm.openai_compat_provider import OpenAICompatProvider

        mock_function = MagicMock(
            name="write_field",
            arguments='{"field_path":"basic_info.workflow_name","value":"报销"}',
        )
        mock_tool_call = MagicMock(id="call_1", function=mock_function)
        mock_message = MagicMock(content="已记录", tool_calls=[mock_tool_call])
        mock_choice = MagicMock(message=mock_message, finish_reason="tool_calls")
        mock_response = MagicMock(
            choices=[mock_choice],
            usage=MagicMock(prompt_tokens=8, completion_tokens=4),
        )

        with patch("alphagent.llm.openai_compat_provider.OpenAI") as mock_client_cls:
            mock_client_cls.return_value.chat.completions.create.return_value = mock_response
            provider = OpenAICompatProvider(
                api_key="test-key",
                model="deepseek-chat",
                base_url="https://api.deepseek.com/v1",
            )
            response = provider.chat(system="system", messages=[], tools=[])

        assert response.text == "已记录"
        assert response.tool_calls[0].arguments["field_path"] == "basic_info.workflow_name"
