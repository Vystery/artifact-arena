from __future__ import annotations

from typing import Protocol


class CandidateGenerator(Protocol):
    def generate(self, requirement: str, context: str, count: int) -> list[tuple[str, str]]: ...
