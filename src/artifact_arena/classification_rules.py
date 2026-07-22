from __future__ import annotations

from .classification_types import ArtifactNeed


def classify_needed_artifacts(
    input_text: str,
    context: str,
    available_profiles: set[str] | None = None,
) -> list[ArtifactNeed]:
    available_profiles = available_profiles or set()
    haystack = f"{input_text} {context}".lower()

    if any(word in haystack for word in ["lyric", "song", "chorus", "verse", "hook", "synth-pop", "suno"]):
        return [
            _need(
                "lyrics",
                "The goal is to improve or create song lyrics.",
                available_profiles,
            )
        ]

    if any(
        word in haystack
        for word in [
            "build",
            "app",
            "game",
            "software",
            "product",
            "kanban",
            "agent",
            "implement",
        ]
    ):
        ids_and_reasons = [
            (
                "product_idea",
                "Clarify and strengthen the initial product idea before specification.",
            ),
            (
                "prd",
                "Define user-facing product behavior, scope, and success criteria.",
            ),
            (
                "implementation_plan",
                "Translate the product spec into a technical build approach.",
            ),
            (
                "kanban_task",
                "Create executable work cards for autonomous worker agents.",
            ),
            (
                "test_plan",
                "Define how QA should validate the built product against the spec.",
            ),
        ]
        return [_need(artifact_id, reason, available_profiles) for artifact_id, reason in ids_and_reasons]

    return [
        _need(
            "idea",
            ("The input appears to be a general idea that should be clarified and optimized."),
            available_profiles,
        ),
        _need(
            "artifact",
            ("A generic artifact profile may be needed if no specialized profile exists."),
            available_profiles,
        ),
    ]


def _need(artifact_id: str, reason: str, available_profiles: set[str]) -> ArtifactNeed:
    return ArtifactNeed(
        id=artifact_id,
        reason=reason,
        exists=artifact_id in available_profiles,
    )
