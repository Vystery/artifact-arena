from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .adapters.heuristic.classifier import build_heuristic_classifier
from .adapters.llm.classifier import build_llm_classifier
from .adapters.profiles.yaml_repository import build_yaml_profile_repository
from .application.use_cases.classify_artifacts import ClassifyArtifactsUseCase
from .application.use_cases.generate_profile import GenerateProfileUseCase
from .application.use_cases.manage_profiles import ManageProfilesUseCase
from .application.use_cases.optimize_prd import OptimizePrdUseCase
from .application.use_cases.optimize_requirement import OptimizeRequirementUseCase
from .config import RunConfig
from .core import GeneratorFunc, JudgeFunc, make_llm_generator, make_llm_judge
from .ports.llm_client import LlmClient as ChatJsonClient
from .providers import build_provider_client


def build_provider_config_from_args(args: Any) -> RunConfig:
    return RunConfig(
        provider=getattr(args, "provider", "heuristic"),
        base_url=getattr(args, "base_url", "http://localhost:1234/v1"),
        model=getattr(args, "model", "gemma-4-e4b"),
        api_key=getattr(args, "api_key", None),
        timeout=getattr(args, "timeout", 120),
        retries=getattr(args, "retries", 2),
    )


def build_provider_client_from_args(args: Any) -> ChatJsonClient | None:
    if getattr(args, "provider", "heuristic") == "heuristic":
        return None
    return build_provider_client(args.provider, build_provider_config_from_args(args))


def build_use_cases(
    args: Any,
    provider_client_builder: Callable[[Any], ChatJsonClient | None] = build_provider_client_from_args,
) -> dict[str, object]:
    repository = build_yaml_profile_repository()
    artifact = repository.load(
        getattr(args, "artifact", "prd"),
        artifact_file=getattr(args, "artifact_file", None),
    )
    client = provider_client_builder(args)
    generator: GeneratorFunc | None = None
    judge_func: JudgeFunc | None = None
    classifier = build_heuristic_classifier()
    if client is not None:
        generator = make_llm_generator(
            client,
            artifact=artifact,
            temperature=args.temperature,
        )
        judge_func = make_llm_judge(
            client,
            artifact=artifact,
            temperature=args.judge_temperature,
        )
        classifier = build_llm_classifier(client)

    return {
        "profiles": ManageProfilesUseCase(repository),
        "classifier": ClassifyArtifactsUseCase(classifier),
        "profile_generator": GenerateProfileUseCase(client),
        "requirement": OptimizeRequirementUseCase(
            artifact,
            generator=generator,
            judge_func=judge_func,
        ),
        "prd": OptimizePrdUseCase(
            artifact,
            generator=generator,
            judge_func=judge_func,
        ),
    }
