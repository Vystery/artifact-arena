from __future__ import annotations

from typing import Protocol

from ..artifacts import EvaluatorPersona


class Judge(Protocol):
    def judge(
        self,
        candidate_a: str,
        candidate_b: str,
        context: str,
        evaluator: EvaluatorPersona,
        original_requirement: str,
    ) -> tuple[str, float, str]: ...
