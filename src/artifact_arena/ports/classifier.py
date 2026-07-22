from __future__ import annotations

from typing import Protocol

from ..classification_types import ArtifactNeed


class ArtifactClassifier(Protocol):
    def classify(
        self,
        input_text: str,
        context: str,
        available_profiles: set[str] | None = None,
    ) -> list[ArtifactNeed]: ...
