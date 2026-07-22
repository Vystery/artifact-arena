from __future__ import annotations

from .providers import ProviderConfig, build_provider_client


def build_provider_config_from_args(args) -> ProviderConfig:
    return ProviderConfig(
        base_url=args.base_url,
        model=args.model,
        api_key=args.api_key,
        timeout=args.timeout,
    )


def build_provider_client_from_args(args):
    if args.provider == "heuristic":
        return None
    return build_provider_client(args.provider, build_provider_config_from_args(args))
