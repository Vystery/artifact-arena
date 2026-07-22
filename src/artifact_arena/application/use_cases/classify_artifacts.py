from __future__ import annotations

from ...classification_types import ArtifactNeed
from ...ports.classifier import ArtifactClassifier
from ..dto import ClassifyArtifactsRequest


class ClassifyArtifactsUseCase:
    def __init__(self, classifier: ArtifactClassifier) -> None:
        self._classifier = classifier

    def execute(self, request: ClassifyArtifactsRequest) -> list[ArtifactNeed]:
        return self._classifier.classify(request.input_text, request.context, request.available_profiles)
