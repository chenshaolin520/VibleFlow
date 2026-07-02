from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ENV_PATTERN = re.compile(r"\$\{([^}]+)\}")


@dataclass
class ProviderConfig:
    type: str
    api_key: str | None
    api_key_env: str | None = None
    base_url: str | None = None
    models: list[str] | None = None

    def resolve_api_key(self) -> str:
        if self.api_key:
            return self.api_key
        if self.api_key_env:
            env_value = os.getenv(self.api_key_env)
            if env_value:
                return env_value
            raise ValueError(f"Environment variable not set: {self.api_key_env}")
        raise ValueError("Provider requires api_key or api_key_env")


@dataclass
class ModelsConfig:
    default_model: str
    providers: dict[str, ProviderConfig]


def _resolve_env(value: str) -> str:
    def replacer(match: re.Match[str]) -> str:
        env_name = match.group(1)
        env_value = os.getenv(env_name)
        if not env_value:
            raise ValueError(f"Environment variable not set: {env_name}")
        return env_value

    return ENV_PATTERN.sub(replacer, value)


def _load_provider(name: str, raw: dict[str, Any]) -> ProviderConfig:
    provider_type = raw["type"]
    api_key_env = raw.get("api_key_env")
    api_key = raw.get("api_key")

    if isinstance(api_key, str):
        api_key = _resolve_env(api_key)

    return ProviderConfig(
        type=provider_type,
        api_key=api_key,
        api_key_env=api_key_env,
        base_url=raw.get("base_url"),
        models=raw.get("models"),
    )


def load_models_config(config_path: Path | None = None) -> ModelsConfig:
    path = config_path or default_config_path()
    if not path.exists():
        raise FileNotFoundError(f"Models config not found: {path}")

    with path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    providers = {
        name: _load_provider(name, provider_raw)
        for name, provider_raw in raw.get("providers", {}).items()
    }

    default_model = raw.get("default")
    if not default_model:
        raise ValueError("Models config requires 'default' model")

    return ModelsConfig(default_model=default_model, providers=providers)


def default_config_path() -> Path:
    return Path(__file__).resolve().parents[1] / "config" / "models.yaml"


def parse_model_ref(model_ref: str) -> tuple[str, str]:
    if "/" not in model_ref:
        raise ValueError(f"Invalid model reference: {model_ref}. Expected provider/model")
    provider_name, model_name = model_ref.split("/", 1)
    if not provider_name or not model_name:
        raise ValueError(f"Invalid model reference: {model_ref}")
    return provider_name, model_name
