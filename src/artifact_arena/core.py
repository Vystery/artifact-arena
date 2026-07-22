from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from typing import Literal

from .adapters.llm.parsing import parse_candidates_response, parse_judge_response
from .artifacts import ArtifactProfile, EvaluatorPersona, load_artifact_profile
from .domain.elo import rank_candidates, update_elo
from .domain.markdown import extract_markdown_bullets
from .domain.models import Candidate, Match, OptimizedPrd, RequirementResult
from .heuristic_scoring import context_hint as _context_hint
from .heuristic_scoring import judge_pair as heuristic_judge_pair
from .ports.llm_client import LlmClient as ChatJsonClient
from .prompts import build_generation_messages, build_judge_messages

JudgeName = Literal["product", "engineering", "qa", "simplicity"]
GeneratorFunc = Callable[[str, str, int], list[tuple[str, str]]]
JudgeFunc = Callable[[str, str, str, EvaluatorPersona, str], tuple[str, float, str]]


def pair_candidates(candidates: Iterable[object]) -> list[tuple[int, int]]:
    candidate_list = list(candidates)
    pairs: list[tuple[int, int]] = []
    for index in range(len(candidate_list)):
        for other_index in range(index + 1, len(candidate_list)):
            pairs.append((index, other_index))
    return pairs


def optimize_requirement(
    requirement: str,
    prd_context: str,
    variations: int = 10,
    min_matches: int = 20,
    judges: list[JudgeName] | None = None,
    seed: int = 7,
    artifact: ArtifactProfile | None = None,
    generator: GeneratorFunc | None = None,
    judge_func: JudgeFunc | None = None,
) -> RequirementResult:
    """Generate candidate rewrites, run a deterministic pairwise tournament, return the winner."""
    if variations < 2:
        raise ValueError("variations must be at least 2")
    if min_matches < 1:
        raise ValueError("min_matches must be at least 1")
    if not requirement.strip():
        raise ValueError("requirement must not be blank")
    if not prd_context.strip():
        raise ValueError("context must not be blank")

    artifact = artifact or load_artifact_profile("prd")
    should_deduplicate = generator is not None
    evaluators = artifact.evaluator_personas
    if generator is None:

        def generator(req: str, ctx: str, count: int) -> list[tuple[str, str]]:
            return _generate_candidate_tuples(req, ctx, count, artifact)

    judge_func = judge_func or heuristic_judge_pair
    generated_candidates = generator(requirement, prd_context, variations)
    if should_deduplicate:
        generated_candidates = _unique_candidates(generated_candidates)
    generated_candidates = generated_candidates[:variations]
    candidates = [Candidate(id=index + 1, generated_by=generated_by, text=text) for index, (generated_by, text) in enumerate(generated_candidates)]
    if len(candidates) < 2:
        raise ValueError("generator must produce at least 2 candidates")
    matches: list[Match] = []
    audit: list[str] = [
        f"Generated {len(candidates)} candidates for requirement: {requirement}",
    ]

    rng = random.Random(seed)
    base_pairs = pair_candidates(candidates)
    schedule: list[tuple[int, int, EvaluatorPersona]] = []
    for evaluator in evaluators:
        shuffled = base_pairs[:]
        rng.shuffle(shuffled)
        schedule.extend((a, b, evaluator) for a, b in shuffled)

    match_limit = min(len(schedule), min_matches)
    for a_index, b_index, evaluator in schedule[:match_limit]:
        a = candidates[a_index]
        b = candidates[b_index]
        winner, confidence, rationale = judge_func(
            a.text,
            b.text,
            prd_context,
            evaluator,
            requirement,
        )
        if winner == "a":
            score_a = 1.0
            winner_id = a.id
            a.wins += 1
            b.losses += 1
        elif winner == "b":
            score_a = 0.0
            winner_id = b.id
            b.wins += 1
            a.losses += 1
        else:
            score_a = 0.5
            winner_id = None
            a.draws += 1
            b.draws += 1

        a.rating, b.rating = update_elo(a.rating, b.rating, score_a)
        a.matches += 1
        b.matches += 1
        match = Match(a.id, b.id, evaluator.id, winner_id, confidence, rationale)
        matches.append(match)
        audit.append(f"{evaluator.id} judged C{a.id} vs C{b.id}: {'draw' if winner_id is None else 'C' + str(winner_id)} ({confidence:.2f}) — {rationale}")

    best = rank_candidates(candidates)[0]
    audit.append(f"Promoted C{best.id} at rating {best.rating} after {len(matches)} matches.")
    ranked = rank_candidates(candidates)
    return RequirementResult(requirement, prd_context, best, ranked, matches, audit)


def _unique_candidates(candidates: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Keep the first occurrence of each non-empty candidate, ignoring whitespace/case."""
    unique: list[tuple[str, str]] = []
    seen: set[str] = set()
    for generated_by, text in candidates:
        normalized = " ".join(text.split()).casefold()
        if normalized and normalized not in seen:
            unique.append((generated_by, text.strip()))
            seen.add(normalized)
    return unique


def optimize_prd(
    prd: str,
    variations: int = 10,
    min_matches: int = 20,
    artifact: ArtifactProfile | None = None,
    generator: GeneratorFunc | None = None,
    judge_func: JudgeFunc | None = None,
    seed: int = 7,
) -> OptimizedPrd:
    requirements = extract_markdown_bullets(prd)
    results: list[RequirementResult] = []
    updated = prd

    for index, requirement in enumerate(requirements):
        result = optimize_requirement(
            requirement,
            prd,
            variations=variations,
            min_matches=min_matches,
            artifact=artifact,
            generator=generator,
            judge_func=judge_func,
            seed=seed + index,
        )
        results.append(result)
        replacement = f"- Original: {requirement}\n  Improved: {result.best.text}"
        updated = updated.replace(f"- {requirement}", replacement, 1)

    return OptimizedPrd(original_prd=prd, updated_prd=updated, requirement_results=results)


def _generate_candidate_tuples(
    requirement: str,
    prd_context: str,
    count: int,
    artifact: ArtifactProfile | None = None,
) -> list[tuple[str, str]]:
    artifact = artifact or load_artifact_profile("prd")
    subject = _clean_requirement(requirement)
    context_hint = _context_hint(prd_context)
    candidates: list[tuple[str, str]] = []
    for index in range(count):
        strategy = artifact.candidate_strategies[index % len(artifact.candidate_strategies)]
        candidates.append(
            (
                strategy.id,
                _heuristic_candidate_text(
                    artifact,
                    strategy.id,
                    subject,
                    context_hint,
                ),
            )
        )
    return candidates


def _heuristic_candidate_text(
    artifact: ArtifactProfile,
    strategy_id: str,
    subject: str,
    context_hint: str,
) -> str:
    if artifact.id == "prd":
        templates = {
            "beneficiary_outcome": "The product must let the relevant user or stakeholder {subject} and clearly understand the resulting outcome.",
            "product_behavior": "When the relevant action occurs, the product must {subject} and update the externally observable product state accordingly.",
            "scope_boundary": "The product must {subject} without adding unrelated actors, channels, platforms, or behaviors beyond the provided context.",
            "acceptance_ready": "The requirement is satisfied when the product can {subject} in a way that is observable, unambiguous, and verifiable as product behavior.",
            "concise": "The product must {subject}.",
            "edge_case_aware": "The product must {subject}, including important boundary cases that affect the visible product outcome.",
        }
        return templates.get(
            strategy_id,
            "The product must {subject} in a way that serves the relevant user or stakeholder.",
        ).format(subject=subject)
    return f"For the {artifact.name}, the artifact must address this requirement: {subject}. Use context terms where relevant: {context_hint}."


def _generate_candidates(requirement: str, prd_context: str, count: int) -> list[Candidate]:
    return [Candidate(id=index + 1, generated_by=generated_by, text=text) for index, (generated_by, text) in enumerate(_generate_candidate_tuples(requirement, prd_context, count))]


def make_llm_generator(
    client: ChatJsonClient,
    artifact: ArtifactProfile | None = None,
    temperature: float = 0.7,
) -> GeneratorFunc:
    artifact = artifact or load_artifact_profile("prd")

    def generator(requirement: str, prd_context: str, count: int) -> list[tuple[str, str]]:
        data = client.chat_json(
            build_generation_messages(requirement, prd_context, count, artifact=artifact),
            temperature=temperature,
        )
        candidates = parse_candidates_response(data)
        if len(candidates) < 2:
            raise ValueError("LLM generator produced fewer than 2 candidates")
        return candidates[:count]

    return generator


def make_llm_judge(
    client: ChatJsonClient,
    artifact: ArtifactProfile | None = None,
    temperature: float = 0.2,
) -> JudgeFunc:
    artifact = artifact or load_artifact_profile("prd")

    def judge(
        candidate_a: str,
        candidate_b: str,
        prd_context: str,
        evaluator: EvaluatorPersona,
        original_requirement: str,
    ) -> tuple[str, float, str]:
        data = client.chat_json(
            build_judge_messages(
                candidate_a,
                candidate_b,
                prd_context,
                evaluator=evaluator,
                artifact=artifact,
                original_requirement=original_requirement,
            ),
            temperature=temperature,
        )
        return parse_judge_response(data)

    return judge


def _clean_requirement(requirement: str) -> str:
    text = requirement.strip().rstrip(".")
    lowered = text.lower()
    prefixes = [
        "the game should ",
        "the app should ",
        "the system should ",
        "the product should ",
        "users should be able to ",
        "the user should be able to ",
        "should ",
    ]
    for prefix in prefixes:
        if lowered.startswith(prefix):
            text = text[len(prefix) :]
            break
    if not text:
        return "satisfy the requirement"
    return text[0].lower() + text[1:]
