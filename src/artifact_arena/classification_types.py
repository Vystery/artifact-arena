from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ArtifactNeed:
    id: str
    reason: str
    exists: bool = False
