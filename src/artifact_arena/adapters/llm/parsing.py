from __future__ import annotations

import json
import re
from typing import Any

from ...provider_errors import ProviderError


def extract_json_object(text: str) -> dict[str, Any]:
    candidates = []
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    candidates.extend(fenced)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidates.append(text[start : end + 1])
    candidates.append(text)

    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise ProviderError("Model did not return a valid JSON object")


def parse_candidates_response(data: dict[str, Any]) -> list[tuple[str, str]]:
    raw_candidates = data.get("candidates")
    if not isinstance(raw_candidates, list) or not raw_candidates:
        raise ProviderError("Candidate response must contain a non-empty 'candidates' list")

    parsed: list[tuple[str, str]] = []
    for item in raw_candidates:
        if not isinstance(item, dict):
            raise ProviderError("Each candidate must be an object")
        generated_by = item.get("generated_by", "llm")
        text = item.get("text")
        if not isinstance(generated_by, str) or not generated_by.strip():
            generated_by = "llm"
        if not isinstance(text, str) or not text.strip():
            raise ProviderError("Each candidate must include non-empty text")
        parsed.append((generated_by.strip(), text.strip()))
    return parsed


def parse_judge_response(data: dict[str, Any]) -> tuple[str, float, str]:
    raw_winner = str(data.get("winner", "")).strip().lower()
    winner_map = {"a": "a", "alternative a": "a", "b": "b", "alternative b": "b", "draw": "draw", "tie": "draw"}
    if raw_winner not in winner_map:
        raise ProviderError("Judge response winner must be A, B, or draw")

    raw_confidence = data.get("confidence", 0.5)
    try:
        confidence = float(raw_confidence)
    except (TypeError, ValueError):
        confidence = 0.5
    confidence = max(0.0, min(1.0, confidence))

    rationale = data.get("rationale", "")
    if not isinstance(rationale, str) or not rationale.strip():
        rationale = "No rationale provided."
    rationale = rationale.strip()

    risks = data.get("risks", [])
    if isinstance(risks, list) and risks:
        clean_risks = [str(risk).strip() for risk in risks if str(risk).strip()]
        if clean_risks:
            rationale = f"{rationale} Risks: {', '.join(clean_risks)}"

    return winner_map[raw_winner], confidence, rationale
