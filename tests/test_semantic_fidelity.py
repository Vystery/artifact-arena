from artifact_arena.artifacts import load_artifact_profile
from artifact_arena.prompts import build_generation_messages, build_judge_messages


def test_prd_profile_contains_semantic_fidelity_and_temporal_precision_guardrails():
    profile = load_artifact_profile("prd")
    text = profile.to_prompt_text().lower()
    evaluator_ids = {persona.id for persona in profile.evaluator_personas}

    assert "semantic_fidelity" in evaluator_ids
    assert "trigger" in text
    assert "timing" in text
    assert "frequency" in text
    assert "weaken" in text or "change the original intent" in text


def test_prompts_preserve_trigger_timing_and_frequency_from_original_requirement():
    profile = load_artifact_profile("prd")
    generation = build_generation_messages(
        requirement="The game should check who wins after each turn.",
        prd_context="Local turn-based board game PRD",
        count=4,
        artifact=profile,
    )
    judge = build_judge_messages(
        candidate_a="Check after both players have moved.",
        candidate_b="Check after each turn.",
        prd_context="Local turn-based board game PRD",
        evaluator=profile.evaluator_personas[0],
        artifact=profile,
        original_requirement="The game should check who wins after each turn.",
    )
    joined = "\n".join(message["content"] for message in generation + judge).lower()

    assert "preserve trigger" in joined
    assert "timing" in joined
    assert "frequency" in joined
    assert "after each turn" in joined
    assert "penalize candidates that change" in joined
