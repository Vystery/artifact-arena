from __future__ import annotations

from .adapters.heuristic.classifier import build_heuristic_classifier
from .adapters.llm.classifier import classify_with_llm as classify_with_llm_adapter
from .classification_types import ArtifactNeed
from .ports.llm_client import LlmClient as ChatJsonClient

_HEURISTIC_CLASSIFIER = build_heuristic_classifier()


def classify_needed_artifacts(
    input_text: str,
    context: str,
    available_profiles: set[str] | None = None,
) -> list[ArtifactNeed]:
    return _HEURISTIC_CLASSIFIER.classify(input_text, context, available_profiles)


def classify_with_llm(
    input_text: str,
    context: str,
    client: ChatJsonClient,
    available_profiles: set[str] | None = None,
) -> list[ArtifactNeed]:
    return classify_with_llm_adapter(input_text, context, client, available_profiles)


def needs_to_dict(needs: list[ArtifactNeed]) -> dict[str, list[dict[str, object]]]:
    return {"needed_artifacts": [need.__dict__ for need in needs]}
