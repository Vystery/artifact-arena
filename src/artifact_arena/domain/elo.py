from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TypeVar


class RankedCandidate(Protocol):
    rating: int
    wins: int
    losses: int
    text: str


T_RankedCandidate = TypeVar("T_RankedCandidate", bound=RankedCandidate)


@dataclass(frozen=True)
class ScoreUpdate:
    rating_a: int
    rating_b: int
    score_a: float
    k: int = 32


def update_elo(rating_a: int, rating_b: int, score_a: float, k: int = 32) -> tuple[int, int]:
    expected_a = 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
    expected_b = 1 - expected_a
    score_b = 1 - score_a
    new_a = rating_a + k * (score_a - expected_a)
    new_b = rating_b + k * (score_b - expected_b)
    return round(new_a), round(new_b)


def rank_candidates(candidates: list[T_RankedCandidate]) -> list[T_RankedCandidate]:
    return sorted(
        candidates,
        key=lambda candidate: (
            candidate.rating,
            candidate.wins,
            -candidate.losses,
            -len(candidate.text),
        ),
        reverse=True,
    )
