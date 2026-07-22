from __future__ import annotations

from collections.abc import Callable

from ...artifacts import ArtifactProfile, EvaluatorPersona
from ...core import optimize_requirement
from ...domain.models import RequirementResult
from ..dto import OptimizeRequirementRequest


class OptimizeRequirementUseCase:
    def __init__(
        self,
        artifact: ArtifactProfile,
        generator: Callable[[str, str, int], list[tuple[str, str]]] | None = None,
        judge_func: Callable[[str, str, str, EvaluatorPersona, str], tuple[str, float, str]] | None = None,
    ) -> None:
        self._artifact = artifact
        self._generator = generator
        self._judge_func = judge_func

    def execute(self, request: OptimizeRequirementRequest) -> RequirementResult:
        return optimize_requirement(
            request.requirement,
            request.context,
            variations=request.variations,
            min_matches=request.min_matches,
            seed=request.seed,
            artifact=self._artifact,
            generator=self._generator,
            judge_func=self._judge_func,
        )
