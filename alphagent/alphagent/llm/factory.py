from __future__ import annotations

from pathlib import Path

from alphagent.llm.anthropic_provider import AnthropicProvider
from alphagent.llm.base import LLMProvider
from alphagent.llm.config import ModelsConfig, load_models_config, parse_model_ref
from alphagent.llm.openai_compat_provider import OpenAICompatProvider


def create_llm_provider(
    model_ref: str | None = None,
    config_path: Path | None = None,
) -> LLMProvider:
    config = load_models_config(config_path)
    resolved_model = model_ref or config.default_model
    provider_name, model_name = parse_model_ref(resolved_model)

    provider_config = config.providers.get(provider_name)
    if provider_config is None:
        available = ", ".join(sorted(config.providers))
        raise ValueError(
            f"Unknown provider '{provider_name}'. Available providers: {available}"
        )

    if provider_config.models and model_name not in provider_config.models:
        allowed = ", ".join(provider_config.models)
        raise ValueError(
            f"Model '{model_name}' is not configured for provider '{provider_name}'. "
            f"Allowed models: {allowed}"
        )

    if provider_config.type == "anthropic":
        return AnthropicProvider(
            api_key=provider_config.resolve_api_key(),
            model=model_name,
        )

    if provider_config.type == "openai_compatible":
        if not provider_config.base_url:
            raise ValueError(
                f"Provider '{provider_name}' requires base_url for openai_compatible type"
            )
        return OpenAICompatProvider(
            api_key=provider_config.resolve_api_key(),
            model=model_name,
            base_url=provider_config.base_url,
        )

    raise ValueError(f"Unsupported provider type: {provider_config.type}")


def get_models_config(config_path: Path | None = None) -> ModelsConfig:
    return load_models_config(config_path)
