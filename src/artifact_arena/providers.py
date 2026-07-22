from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .adapters.llm.openai_compatible import (
    OpenAICompatibleClient,
    build_lm_studio_client,
    build_local_lm_studio_client,
    build_openai_compatible_client,
)
from .adapters.llm.parsing import extract_json_object, parse_candidates_response, parse_judge_response
from .config import RunConfig
from .ports.llm_client import LlmClient as ChatJsonClient
from .provider_errors import ProviderError

__all__ = [
    "ProviderError",
    "ChatJsonClient",
    "ProviderConfig",
    "ProviderFactory",
    "register_provider",
    "get_registered_provider_names",
    "build_provider_client",
    "extract_json_object",
    "parse_candidates_response",
    "parse_judge_response",
    "OpenAICompatibleClient",
    "build_openai_compatible_client",
    "build_local_lm_studio_client",
    "build_lm_studio_client",
]


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str = "http://localhost:1234/v1"
    model: str = "gemma-4-e4b"
    api_key: str | None = None
    timeout: int = 120
    retries: int = 2


ProviderFactory = Callable[[RunConfig], ChatJsonClient]


_PROVIDER_REGISTRY: dict[str, ProviderFactory] = {}


def register_provider(name: str, factory: ProviderFactory) -> None:
    _PROVIDER_REGISTRY[name] = factory


def get_registered_provider_names() -> list[str]:
    return sorted(_PROVIDER_REGISTRY)


def build_provider_client(provider: str, config: RunConfig) -> ChatJsonClient:
    try:
        factory = _PROVIDER_REGISTRY[provider]
    except KeyError as exc:
        raise ValueError(f"Unknown provider: {provider}") from exc
    return factory(config)


register_provider("lm-studio", build_lm_studio_client)
register_provider("openai-compatible", build_openai_compatible_client)
