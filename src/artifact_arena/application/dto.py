from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizeRequirementRequest:
    requirement: str
    context: str
    variations: int = 10
    min_matches: int = 20
    seed: int = 7


@dataclass(frozen=True)
class OptimizePrdRequest:
    prd: str
    variations: int = 10
    min_matches: int = 20
    seed: int = 7


@dataclass(frozen=True)
class ClassifyArtifactsRequest:
    input_text: str
    context: str = ""
    available_profiles: set[str] | None = None
