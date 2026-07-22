from __future__ import annotations

from typing import Any, Protocol

from ..artifacts import ArtifactProfile


class ProfileRepository(Protocol):
    def load(self, artifact: str = "prd", artifact_file: str | None = None) -> ArtifactProfile: ...

    def list(self) -> list[str]: ...

    def to_yaml(self, profile: ArtifactProfile) -> str: ...

    def generate(self, artifact_id: str, description: str) -> ArtifactProfile: ...

    def from_mapping(self, data: dict[str, Any]) -> ArtifactProfile: ...
