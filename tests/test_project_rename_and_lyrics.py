import pytest

from artifact_arena.artifacts import load_artifact_profile
from artifact_arena.cli import main


def test_loads_builtin_lyrics_artifact_profile_from_yaml():
    profile = load_artifact_profile("lyrics")
    text = profile.to_prompt_text().lower()
    evaluator_ids = {persona.id for persona in profile.evaluator_personas}

    assert profile.id == "lyrics"
    assert profile.name == "Lyrics"
    assert "emotional" in text
    assert "rhythm" in text or "meter" in text
    assert "hook" in text
    assert {"emotional_resonance", "imagery", "rhythm_and_singability", "originality", "genre_fit"}.issubset(evaluator_ids)


def test_cli_has_generic_optimize_alias_and_uses_artifact_arena_name(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    output = capsys.readouterr().out

    assert exc.value.code == 0
    assert "artifact-arena" in output
    assert "optimize" in output


def test_optimize_alias_accepts_generic_input_and_lyrics_artifact(capsys):
    exit_code = main(
        [
            "optimize",
            "--artifact",
            "lyrics",
            "--input",
            "I keep walking through the rain",
            "--context",
            "Melancholic synth-pop chorus about recovery and hope",
            "--variations",
            "3",
            "--min-matches",
            "3",
        ]
    )
    output = capsys.readouterr().out

    assert exit_code == 0
    assert "Artifact Arena Result" in output
    assert "Original:" in output
    assert "Best version" in output
