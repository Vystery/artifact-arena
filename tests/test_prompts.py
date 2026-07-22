from artifact_arena.artifacts import load_artifact_profile
from artifact_arena.prompts import build_generation_messages, build_judge_messages


def test_generation_prompt_requests_diverse_json_candidates():
    profile = load_artifact_profile("prd")
    messages = build_generation_messages(
        requirement="The system should let users reset passwords.",
        prd_context="SaaS account recovery PRD",
        count=7,
        artifact=profile,
    )
    joined = "\n".join(message["content"] for message in messages)

    assert "The system should let users reset passwords." in joined
    assert "SaaS account recovery PRD" in joined
    assert "7" in joined
    assert '"candidates"' in joined
    assert "Product Requirements Document" in joined
    assert "not a technical design" in joined
    assert "not a QA test plan" in joined
    assert "Use the domain-specific actors" in joined
    assert "tic tac toe" not in joined.lower()
    assert "player" not in joined.lower()


def test_judge_prompt_uses_artifact_evaluator_persona_not_profession_judge():
    profile = load_artifact_profile("prd")
    persona = profile.evaluator_personas[0]
    messages = build_judge_messages(
        candidate_a="A text",
        candidate_b="B text",
        prd_context="Full PRD",
        evaluator=persona,
        artifact=profile,
        original_requirement="Users should reset passwords.",
    )
    joined = "\n".join(message["content"] for message in messages)

    assert "A text" in joined
    assert "B text" in joined
    assert "Full PRD" in joined
    assert persona.name in joined
    assert persona.goal in joined
    assert "better Product Requirements Document candidate" in joined
    assert "not a technical design" in joined
    assert "not a QA test plan" in joined
    assert "rating" not in joined.lower()
    assert "generated_by" not in joined.lower()
    assert "qa judge" not in joined.lower()
    assert "engineering judge" not in joined.lower()
