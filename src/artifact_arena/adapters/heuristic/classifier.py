from __future__ import annotations

from ...classification_rules import classify_needed_artifacts as classify_needed_artifacts_heuristic
from ...classification_types import ArtifactNeed
from ...ports.classifier import ArtifactClassifier


class HeuristicArtifactClassifier:
    def classify(
        self,
        input_text: str,
        context: str,
        available_profiles: set[str] | None = None,
    ) -> list[ArtifactNeed]:
        return classify_needed_artifacts_heuristic(input_text, context, available_profiles)


def build_heuristic_classifier() -> ArtifactClassifier:
    return HeuristicArtifactClassifier()
