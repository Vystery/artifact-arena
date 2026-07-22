from __future__ import annotations

from .artifacts import ArtifactProfile, EvaluatorPersona, load_artifact_profile


def build_generation_messages(
    requirement: str,
    prd_context: str,
    count: int,
    artifact: ArtifactProfile | None = None,
) -> list[dict[str, str]]:
    artifact = artifact or load_artifact_profile("prd")
    strategies = "\n".join(f"- {s.id}: {s.description}" for s in artifact.candidate_strategies)
    prefer = "\n".join(f"- {item}" for item in artifact.global_prefer)
    penalize = "\n".join(f"- {item}" for item in artifact.global_penalize)
    return [
        {
            "role": "system",
            "content": ("You generate high-quality artifact candidates. Return strict JSON only. Do not wrap JSON in markdown."),
        },
        {
            "role": "user",
            "content": f"""
Generate {count} diverse rewritten versions of this single requirement for the target artifact.

{artifact.to_prompt_text()}

Full context:
{prd_context}

Original requirement:
{requirement}

Candidate strategies to use:
{strategies}

Global preferences:
{prefer}

Global penalties:
{penalize}

Rules:
- Preserve the original intent.
- Preserve trigger, timing, frequency, actor, condition, and outcome from the original requirement unless the context explicitly says they should change.
- Optimize for the artifact's stated purpose and audiences.
- Use the domain-specific actors and terminology from the provided context.
- Do not import examples, actors, or terminology that are not present in the context.
- If this artifact is a Product Requirements Document, keep candidates PRD-style: not a technical design, not an implementation plan, and not a QA test plan.
- Each candidate must stand alone.

Return strict JSON with this exact shape:
{{
  "candidates": [
    {{"generated_by": "beneficiary_outcome", "text": "..."}},
    {{"generated_by": "product_behavior", "text": "..."}},
    {{"generated_by": "scope_boundary", "text": "..."}}
  ]
}}
""".strip(),
        },
    ]


def build_judge_messages(
    candidate_a: str,
    candidate_b: str,
    prd_context: str,
    evaluator: EvaluatorPersona | str,
    artifact: ArtifactProfile | None = None,
    original_requirement: str | None = None,
) -> list[dict[str, str]]:
    artifact = artifact or load_artifact_profile("prd")
    if isinstance(evaluator, str):
        evaluator = _fallback_evaluator(evaluator)
    prefer = "\n".join(f"- {item}" for item in evaluator.prefer)
    penalize = "\n".join(f"- {item}" for item in evaluator.penalize)
    global_prefer = "\n".join(f"- {item}" for item in artifact.global_prefer)
    global_penalize = "\n".join(f"- {item}" for item in artifact.global_penalize)
    return [
        {
            "role": "system",
            "content": (f"You are the {evaluator.name}. Return strict JSON only. Do not wrap JSON in markdown."),
        },
        {
            "role": "user",
            "content": f"""
Compare two alternative artifact candidates blindly. Choose the better {artifact.name} candidate for the stated artifact purpose.

{artifact.to_prompt_text()}

Full context:
{prd_context}

Original requirement to preserve:
{original_requirement or "Not provided. Preserve the meaning implied by the candidates and context."}

Evaluator persona:
Name: {evaluator.name}
Goal: {evaluator.goal}
Prefer:
{prefer}
Penalize:
{penalize}

Global artifact preferences:
{global_prefer}

Global artifact penalties:
{global_penalize}

Important framing:
- Evaluate the candidates as {artifact.name} content, not as another artifact type.
- Penalize candidates that change the original requirement's trigger, timing, frequency, actor, condition, or outcome unless the context explicitly requires that change.
- Use the domain-specific actors and terminology from the provided context.
- Do not reward examples, actors, or terminology that are not present in the context.
- For a Product Requirements Document, prefer user/customer/stakeholder outcomes and observable product behavior.
- For a Product Requirements Document, penalize candidates that are a technical design, implementation plan, or QA test plan.

Alternative A:
{candidate_a}

Alternative B:
{candidate_b}

Return strict JSON with this exact shape:
{{
  "winner": "A" | "B" | "draw",
  "confidence": 0.0,
  "rationale": "short reason",
  "risks": ["optional risk"]
}}
""".strip(),
        },
    ]


def _fallback_evaluator(name: str) -> EvaluatorPersona:
    return EvaluatorPersona(
        id=name,
        name=f"{name} Evaluator",
        goal="Select the candidate that best fits the target artifact purpose.",
        prefer=["clear artifact fit", "preserves original intent"],
        penalize=["unrelated scope", "wrong artifact type"],
    )
