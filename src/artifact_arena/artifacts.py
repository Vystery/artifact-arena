from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any, cast

import yaml  # type: ignore[import-untyped]


@dataclass(frozen=True)
class CandidateStrategy:
    id: str
    description: str


@dataclass(frozen=True)
class EvaluatorPersona:
    id: str
    name: str
    goal: str
    prefer: list[str]
    penalize: list[str]


@dataclass(frozen=True)
class ArtifactProfile:
    id: str
    name: str
    description: str
    primary_purpose: str
    primary_audience: list[str]
    secondary_audience: list[str]
    global_prefer: list[str]
    global_penalize: list[str]
    candidate_strategies: list[CandidateStrategy]
    evaluator_personas: list[EvaluatorPersona]

    def to_prompt_text(self) -> str:
        return "\n".join(
            [
                f"Artifact: {self.name} ({self.id})",
                f"Description: {self.description}",
                f"Primary purpose: {self.primary_purpose}",
                "Primary audience: " + ", ".join(self.primary_audience),
                "Secondary audience: " + ", ".join(self.secondary_audience),
                "Prefer: " + "; ".join(self.global_prefer),
                "Penalize: " + "; ".join(self.global_penalize),
            ]
        )


def load_artifact_profile(artifact: str = "prd", artifact_file: str | None = None) -> ArtifactProfile:
    if artifact_file:
        data = _load_yaml_file(Path(artifact_file))
    else:
        data = _load_builtin_yaml(artifact)
    return _profile_from_mapping(data)


def list_builtin_artifact_profiles() -> list[str]:
    files = resources.files("artifact_arena.artifact_profiles").iterdir()
    return sorted(path.name.removesuffix(".yaml") for path in files if path.name.endswith(".yaml"))


def profile_to_mapping(profile: ArtifactProfile) -> dict[str, Any]:
    return {
        "id": profile.id,
        "name": profile.name,
        "description": profile.description,
        "primary_purpose": profile.primary_purpose,
        "primary_audience": profile.primary_audience,
        "secondary_audience": profile.secondary_audience,
        "global_prefer": profile.global_prefer,
        "global_penalize": profile.global_penalize,
        "candidate_strategies": [strategy.__dict__ for strategy in profile.candidate_strategies],
        "evaluator_personas": [persona.__dict__ for persona in profile.evaluator_personas],
    }


def profile_to_yaml(profile: ArtifactProfile) -> str:
    return cast(str, yaml.safe_dump(profile_to_mapping(profile), sort_keys=False, allow_unicode=True))


def generated_profile_mapping(artifact_id: str, description: str) -> dict[str, Any]:
    readable_name = artifact_id.replace("-", " ").replace("_", " ").title()
    return {
        "id": artifact_id,
        "name": readable_name,
        "description": description,
        "primary_purpose": f"Optimize {readable_name.lower()} artifacts for their stated context and downstream use.",
        "primary_audience": ["primary stakeholders", "artifact consumers"],
        "secondary_audience": ["reviewers", "downstream agents", "collaborators"],
        "global_prefer": [
            "preserves the original intent",
            "fits the supplied context",
            "is specific and actionable for the artifact type",
            "avoids unnecessary scope or unsupported assumptions",
        ],
        "global_penalize": [
            "changes the original intent without reason",
            "ignores the supplied context",
            "adds unsupported details",
            "uses vague or generic language",
        ],
        "candidate_strategies": [
            {"id": "clarity", "description": "Improve clarity and remove ambiguity."},
            {"id": "context_fit", "description": "Fit the artifact closely to the supplied context."},
            {"id": "completeness", "description": "Include missing details required for the artifact to be useful."},
            {"id": "simplicity", "description": "Reduce unnecessary complexity while preserving intent."},
            {
                "id": "risk_awareness",
                "description": "Account for important risks, edge cases, or constraints.",
            },
        ],
        "evaluator_personas": [
            {
                "id": "semantic_fidelity",
                "name": "Semantic Fidelity Evaluator",
                "goal": ("Select the candidate that best preserves the original intent while improving the artifact."),
                "prefer": [
                    "original intent is preserved",
                    "context constraints are respected",
                ],
                "penalize": [
                    "meaning drift",
                    "unsupported additions",
                    "contradictions with context",
                ],
            },
            {
                "id": "clarity",
                "name": "Clarity Evaluator",
                "goal": ("Select the candidate that is clearest for the artifact's primary audience."),
                "prefer": [
                    "unambiguous wording",
                    "clear structure",
                    "specific language",
                ],
                "penalize": [
                    "vague wording",
                    "confusing structure",
                    "hidden assumptions",
                ],
            },
            {
                "id": "usefulness",
                "name": "Usefulness Evaluator",
                "goal": ("Select the candidate that is most useful for downstream consumers or agents."),
                "prefer": [
                    "actionable output",
                    "complete enough for use",
                    "fits downstream workflow",
                ],
                "penalize": [
                    "missing critical details",
                    "overly abstract output",
                    "unusable output",
                ],
            },
            {
                "id": "scope_discipline",
                "name": "Scope Discipline Evaluator",
                "goal": ("Select the candidate that avoids unnecessary or unsupported expansion."),
                "prefer": ["minimal sufficient scope", "no unsupported assumptions"],
                "penalize": [
                    "feature creep",
                    "unrequested additions",
                    "over-specification",
                ],
            },
        ],
    }


def generate_artifact_profile(artifact_id: str, description: str) -> ArtifactProfile:
    return profile_from_mapping(generated_profile_mapping(artifact_id, description))


def profile_from_mapping(data: dict[str, Any]) -> ArtifactProfile:
    return _profile_from_mapping(data)


def _load_yaml_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Artifact profile file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Artifact profile must be a YAML mapping: {path}")
    return cast(dict[str, Any], data)


def _load_builtin_yaml(artifact: str) -> dict[str, Any]:
    resource_name = f"{artifact}.yaml"
    try:
        text = (
            resources.files("artifact_arena.artifact_profiles")
            .joinpath(
                resource_name,
            )
            .read_text(encoding="utf-8")
        )
    except FileNotFoundError as exc:
        raise ValueError(f"Unknown built-in artifact profile: {artifact}") from exc
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError(f"Built-in artifact profile must be a YAML mapping: {artifact}")
    return cast(dict[str, Any], data)


def _profile_from_mapping(data: dict[str, Any]) -> ArtifactProfile:
    strategies = [
        CandidateStrategy(
            id=_required_string(item, "id"),
            description=_required_string(item, "description"),
        )
        for item in _required_list(data, "candidate_strategies")
    ]
    personas = [
        EvaluatorPersona(
            id=_required_string(item, "id"),
            name=_required_string(item, "name"),
            goal=_required_string(item, "goal"),
            prefer=_string_list(item.get("prefer", []), "prefer"),
            penalize=_string_list(item.get("penalize", []), "penalize"),
        )
        for item in _required_list(data, "evaluator_personas")
    ]
    return ArtifactProfile(
        id=_required_string(data, "id"),
        name=_required_string(data, "name"),
        description=_required_string(data, "description"),
        primary_purpose=_required_string(data, "primary_purpose"),
        primary_audience=_string_list(
            data.get("primary_audience", []),
            "primary_audience",
        ),
        secondary_audience=_string_list(
            data.get("secondary_audience", []),
            "secondary_audience",
        ),
        global_prefer=_string_list(data.get("global_prefer", []), "global_prefer"),
        global_penalize=_string_list(
            data.get("global_penalize", []),
            "global_penalize",
        ),
        candidate_strategies=strategies,
        evaluator_personas=personas,
    )


def _required_string(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Artifact profile field '{key}' must be a non-empty string")
    return value


def _required_list(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = data.get(key)
    if not isinstance(value, list) or not value:
        raise ValueError(f"Artifact profile field '{key}' must be a non-empty list")
    if not all(isinstance(item, dict) for item in value):
        raise ValueError(f"Artifact profile field '{key}' must contain mappings")
    return value


def _string_list(value: Any, key: str) -> list[str]:
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    if not isinstance(value, list):
        raise ValueError(f"Artifact profile field '{key}' must be a list of strings")
    cleaned = [str(item).strip() for item in value if str(item).strip()]
    if not cleaned:
        raise ValueError(f"Artifact profile field '{key}' must be a list of strings")
    return cleaned
