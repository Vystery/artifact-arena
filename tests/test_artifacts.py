from artifact_arena.artifacts import ArtifactProfile, load_artifact_profile


def test_loads_builtin_prd_artifact_profile_from_yaml():
    profile = load_artifact_profile("prd")

    assert profile.id == "prd"
    assert profile.name == "Product Requirements Document"
    assert "implementation details" in " ".join(profile.global_penalize).lower()
    assert len(profile.candidate_strategies) >= 5
    assert len(profile.evaluator_personas) >= 5


def test_builtin_prd_profile_is_generic_not_game_specific():
    profile = load_artifact_profile("prd")
    text = profile.to_prompt_text().lower()

    assert "tic tac toe" not in text
    assert "player" not in text
    assert "game" not in text
    assert "user" in text or "customer" in text or "stakeholder" in text


def test_loads_custom_artifact_profile_from_yaml_file(tmp_path):
    artifact_file = tmp_path / "policy.yaml"
    artifact_file.write_text(
        """
id: policy
name: Policy Document
description: Optimizes policy statements.
primary_purpose: Define clear organizational policy.
primary_audience:
  - employees
secondary_audience:
  - managers
global_prefer:
  - clear obligation
global_penalize:
  - vague wording
candidate_strategies:
  - id: obligation_clarity
    description: Clarify who must do what.
evaluator_personas:
  - id: policy_clarity
    name: Policy Clarity Evaluator
    goal: Select the clearer policy statement.
    prefer:
      - clear obligation
    penalize:
      - vague wording
""".strip(),
        encoding="utf-8",
    )

    profile = load_artifact_profile(artifact_file=str(artifact_file))

    assert isinstance(profile, ArtifactProfile)
    assert profile.id == "policy"
    assert profile.evaluator_personas[0].id == "policy_clarity"
