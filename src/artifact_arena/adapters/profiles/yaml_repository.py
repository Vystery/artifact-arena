from __future__ import annotations

from typing import Any

from ...artifacts import (
    ArtifactProfile,
    generate_artifact_profile,
    list_builtin_artifact_profiles,
    load_artifact_profile,
    profile_from_mapping,
    profile_to_yaml,
)
from ...ports.profile_repository import ProfileRepository


class YamlProfileRepository:
    def load(self, artifact: str = "prd", artifact_file: str | None = None) -> ArtifactProfile:
        return load_artifact_profile(artifact, artifact_file=artifact_file)

    def list(self) -> list[str]:
        return list_builtin_artifact_profiles()

    def to_yaml(self, profile: ArtifactProfile) -> str:
        return profile_to_yaml(profile)

    def generate(self, artifact_id: str, description: str) -> ArtifactProfile:
        return generate_artifact_profile(artifact_id, description)

    def from_mapping(self, data: dict[str, Any]) -> ArtifactProfile:
        return profile_from_mapping(data)


def build_yaml_profile_repository() -> ProfileRepository:
    return YamlProfileRepository()
