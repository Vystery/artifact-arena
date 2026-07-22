"""artifact-arena: configurable artifact optimization tournament."""

from .core import optimize_prd, optimize_requirement
from .domain.models import (
    Candidate,
    Match,
    OptimizedPrd,
    RequirementResult,
)

__all__ = [
    "Candidate",
    "Match",
    "OptimizedPrd",
    "RequirementResult",
    "optimize_prd",
    "optimize_requirement",
]
