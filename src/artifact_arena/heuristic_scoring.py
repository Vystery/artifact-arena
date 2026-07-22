from __future__ import annotations

import math
import re

from .artifacts import EvaluatorPersona


def judge_pair(a: str, b: str, context: str, evaluator: EvaluatorPersona, original_requirement: str) -> tuple[str, float, str]:
    score_a = score_candidate(a, context, evaluator)
    score_b = score_candidate(b, context, evaluator)
    delta = abs(score_a - score_b)
    confidence = min(0.95, 0.55 + delta / 20)
    if math.isclose(score_a, score_b, abs_tol=0.25):
        return "draw", 0.5, "Both alternatives are similarly useful."
    if score_a > score_b:
        return "a", confidence, f"Alternative A better matches {evaluator.id} criteria."
    return "b", confidence, f"Alternative B better matches {evaluator.id} criteria."


def score_candidate(text: str, context: str, evaluator: EvaluatorPersona) -> float:
    lower = text.lower()
    score = 0.0
    for term in evaluator.prefer:
        score += keyword_overlap_score(lower, term) * 1.5
    for term in evaluator.penalize:
        score -= keyword_overlap_score(lower, term) * 2.0
    universal = ["must", "when", "then", "outcome", "behavior", "clear", "observable", "user", "customer", "stakeholder"]
    for term in universal:
        if term in lower:
            score += 1.0
    penalty_terms = ["function", "class", "method", "algorithm", "implement a", "test case", "verify that", "unit test"]
    for term in penalty_terms:
        if term in lower:
            score -= 1.0
    if 120 <= len(text) <= 360:
        score += 2.0
    elif len(text) > 600:
        score -= 2.0
    context_terms = set(re.findall(r"[a-z0-9]+", context_hint(context)))
    score += min(3.0, sum(1 for term in context_terms if term in lower) * 0.75)
    return score


def keyword_overlap_score(candidate_text: str, phrase: str) -> float:
    phrase_lower = phrase.lower()
    score = 0.0
    if phrase_lower in candidate_text:
        score += 2.0
    words = [word for word in re.findall(r"[a-z0-9]+", phrase_lower) if len(word) > 3]
    if words:
        score += sum(1 for word in words if word in candidate_text) / len(words)
    return score


def context_hint(prd_context: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", prd_context.lower())
    if not words:
        return "the product context"
    important = [w for w in words if len(w) > 3 and w not in {"with", "that", "this", "from", "requirements", "context"}]
    return " ".join(important[:8]) or "the product context"
