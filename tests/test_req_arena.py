import pytest

from artifact_arena.artifacts import load_artifact_profile
from artifact_arena.core import optimize_prd, optimize_requirement, pair_candidates, update_elo


def test_update_elo_winner_gains_and_loser_drops():
    winner, loser = update_elo(1500, 1500, score_a=1.0, k=32)

    assert winner == 1516
    assert loser == 1484


def test_pair_candidates_generates_unique_round_robin_pairs():
    pairs = pair_candidates(["a", "b", "c", "d"])

    assert pairs == [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]


def test_optimize_requirement_returns_ranked_best_candidate_with_audit_trail():
    result = optimize_requirement(
        requirement="The game should check who wins.",
        prd_context="Browser-based tic tac toe game for two local players. It needs a 3x3 board, turn handling, win/draw detection, and reset.",
        variations=8,
        min_matches=10,
    )

    assert result.original == "The game should check who wins."
    assert result.best.text != result.original
    assert "must the game" not in result.best.text.lower()
    assert "the game check" not in result.best.text.lower()
    assert "product" in result.best.text.lower()
    assert "product behavior" in result.best.text.lower() or "outcome" in result.best.text.lower() or "observable" in result.best.text.lower()
    assert result.best.rating > 1500
    assert result.matches_played >= 10
    assert len(result.candidates) == 8
    assert result.audit


def test_optimize_requirement_accepts_injected_generator_and_judge():
    def generator(requirement, prd_context, count):
        return [
            ("weak", "The game should know the winner."),
            ("strong", "After every move, the game must check all eight win lines, announce the winner, and prevent further moves."),
        ]

    def judge(candidate_a, candidate_b, prd_context, evaluator, original_requirement):
        assert original_requirement == "The game should check who wins."
        return "b", 0.9, "B is more testable."

    result = optimize_requirement(
        requirement="The game should check who wins.",
        prd_context="Browser tic tac toe",
        variations=2,
        min_matches=1,
        generator=generator,
        judge_func=judge,
    )

    assert result.best.text.startswith("After every move")
    assert result.best.generated_by == "strong"
    assert result.matches_played == 1


def test_optimize_requirement_discards_duplicate_candidates_before_tournament():
    def generator(requirement, prd_context, count):
        return [
            ("first", "The product must show the winner."),
            ("duplicate", "  the product must show the winner.  "),
            ("second", "The product must show the winner and prevent further moves."),
        ]

    result = optimize_requirement(
        requirement="The game should check who wins.",
        prd_context="Browser tic tac toe",
        variations=3,
        min_matches=1,
        generator=generator,
    )

    assert len(result.candidates) == 2
    assert {candidate.generated_by for candidate in result.candidates} == {"first", "second"}


@pytest.mark.parametrize("requirement,context", [("", "Context"), ("Requirement", "  ")])
def test_optimize_requirement_rejects_blank_inputs(requirement, context):
    with pytest.raises(ValueError):
        optimize_requirement(requirement, context)


def test_optimize_requirement_accepts_artifact_profile_evaluator_personas():
    profile = load_artifact_profile("prd")
    seen_evaluators = []

    def generator(requirement, prd_context, count):
        return [
            ("outcome", "Users can reset their password and regain access to their account."),
            ("implementation", "Build a resetPassword function that sends a token."),
        ]

    def judge(candidate_a, candidate_b, prd_context, evaluator, original_requirement):
        seen_evaluators.append(evaluator.id)
        return "a", 0.9, "A is more appropriate for the artifact."

    result = optimize_requirement(
        requirement="Users should reset passwords.",
        prd_context="Account recovery PRD",
        variations=2,
        min_matches=2,
        artifact=profile,
        generator=generator,
        judge_func=judge,
    )

    assert result.best.generated_by == "outcome"
    assert seen_evaluators
    assert all(evaluator in {p.id for p in profile.evaluator_personas} for evaluator in seen_evaluators)


def test_optimize_prd_rewrites_each_bullet_requirement_and_preserves_markdown_shape():
    prd = """# Tic Tac Toe PRD

Context: Browser-based tic tac toe game.

Requirements:
- The game should show a board.
- The game should check who wins.
"""

    result = optimize_prd(prd, variations=6, min_matches=6)

    assert result.requirements_processed == 2
    assert "# Tic Tac Toe PRD" in result.updated_prd
    assert "Original:" in result.updated_prd
    assert "Improved:" in result.updated_prd
    assert "The game should show a board." in result.updated_prd
    assert "The game should check who wins." in result.updated_prd
