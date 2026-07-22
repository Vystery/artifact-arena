from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Candidate:
    id: int
    text: str
    generated_by: str
    rating: int = 1500
    matches: int = 0
    wins: int = 0
    losses: int = 0
    draws: int = 0


@dataclass
class Match:
    candidate_a: int
    candidate_b: int
    judge: str
    winner: int | None
    confidence: float
    rationale: str


@dataclass
class RequirementResult:
    original: str
    prd_context: str
    best: Candidate
    candidates: list[Candidate]
    matches: list[Match] = field(default_factory=list)
    audit: list[str] = field(default_factory=list)

    @property
    def matches_played(self) -> int:
        return len(self.matches)


@dataclass
class OptimizedPrd:
    original_prd: str
    updated_prd: str
    requirement_results: list[RequirementResult]

    @property
    def requirements_processed(self) -> int:
        return len(self.requirement_results)
