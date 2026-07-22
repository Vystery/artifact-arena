from __future__ import annotations

from collections.abc import Callable

from ...artifacts import ArtifactProfile, EvaluatorPersona
from ...core import optimize_prd
from ...domain.models import OptimizedPrd
from ..dto import OptimizePrdRequest


class OptimizePrdUseCase:
    def __init__(
        self,
        artifact: ArtifactProfile,
        generator: Callable[[str, str, int], list[tuple[str, str]]] | None = None,
        judge_func: Callable[[str, str, str, EvaluatorPersona, str], tuple[str, float, str]] | None = None,
    ) -> None:
        self._artifact = artifact
        self._generator = generator
        self._judge_func = judge_func

    def execute(self, request: OptimizePrdRequest) -> OptimizedPrd:
        return optimize_prd(
            request.prd,
            variations=request.variations,
            min_matches=request.min_matches,
            artifact=self._artifact,
            generator=self._generator,
            judge_func=self._judge_func,
        )
