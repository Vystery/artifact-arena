from __future__ import annotations

from ...artifacts import ArtifactProfile
from ...ports.profile_repository import ProfileRepository


class ManageProfilesUseCase:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def list(self) -> list[str]:
        return self._repository.list()

    def inspect(self, artifact: str, artifact_file: str | None = None) -> ArtifactProfile:
        return self._repository.load(artifact, artifact_file=artifact_file)

    def generate(self, artifact_id: str, description: str) -> ArtifactProfile:
        return self._repository.generate(artifact_id, description)
