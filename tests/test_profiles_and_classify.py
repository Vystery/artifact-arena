from pathlib import Path

import yaml

from artifact_arena.artifacts import load_artifact_profile
from artifact_arena.cli import main


def test_profiles_list_shows_builtin_prd_and_lyrics(capsys):
    assert main(["profiles", "list"]) == 0
    output = capsys.readouterr().out

    assert "prd" in output
    assert "lyrics" in output


def test_profiles_inspect_outputs_profile_yaml(capsys):
    assert main(["profiles", "inspect", "lyrics"]) == 0
    data = yaml.safe_load(capsys.readouterr().out)

    assert data["id"] == "lyrics"
    assert "evaluator_personas" in data


def test_profiles_generate_writes_valid_yaml_profile(tmp_path: Path):
    output = tmp_path / "implementation-plan.yaml"

    assert (
        main(
            [
                "profiles",
                "generate",
                "--id",
                "implementation-plan",
                "--description",
                "Implementation plan for autonomous software development agents",
                "--output",
                str(output),
            ]
        )
        == 0
    )

    profile = load_artifact_profile(artifact_file=str(output))
    assert profile.id == "implementation-plan"
    assert profile.candidate_strategies
    assert profile.evaluator_personas


def test_profiles_generate_supports_ai_provider_flags(capsys):
    try:
        main(["profiles", "generate", "--help"])
    except SystemExit as exc:
        assert exc.code == 0
    output = capsys.readouterr().out

    assert "--provider" in output
    assert "lm-studio" in output


def test_classify_software_product_goal_returns_needed_artifacts(capsys):
    assert (
        main(
            [
                "classify",
                "--provider",
                "heuristic",
                "--input",
                "Build me a tic tac toe game",
                "--context",
                "Autonomous software product build with Kanban worker agents",
                "--json",
            ]
        )
        == 0
    )
    data = yaml.safe_load(capsys.readouterr().out)
    ids = [item["id"] for item in data["needed_artifacts"]]

    assert "prd" in ids
    assert "implementation_plan" in ids
    assert "kanban_task" in ids
    assert "test_plan" in ids


def test_classify_lyrics_goal_returns_lyrics_artifact(capsys):
    assert (
        main(
            [
                "classify",
                "--provider",
                "heuristic",
                "--input",
                "Rewrite these lyrics for a darker chorus",
                "--context",
                "Lyrics for melancholic synth-pop",
                "--json",
            ]
        )
        == 0
    )
    data = yaml.safe_load(capsys.readouterr().out)
    ids = [item["id"] for item in data["needed_artifacts"]]

    assert ids[0] == "lyrics"


def test_classify_uses_llm_provider_when_requested(monkeypatch, capsys):
    class FakeClient:
        def chat_json(self, messages, temperature=0.0):
            return {
                "needed_artifacts": [
                    {"id": "prd", "reason": "Product behavior and scope are needed."},
                    {"id": "test_plan", "reason": "QA validation is needed."},
                ]
            }

    monkeypatch.setattr("artifact_arena.cli.build_provider_client_from_args", lambda args: FakeClient())

    assert (
        main(
            [
                "classify",
                "--input",
                "Build me a tic tac toe game",
                "--context",
                "Autonomous software product build with Kanban worker agents",
                "--json",
            ]
        )
        == 0
    )
    data = yaml.safe_load(capsys.readouterr().out)
    ids = [item["id"] for item in data["needed_artifacts"]]

    assert ids == ["prd", "test_plan"]
