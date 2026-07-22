import json

from artifact_arena import cli


def test_cli_reports_provider_errors_without_traceback(monkeypatch, capsys):
    def boom(*args, **kwargs):
        from artifact_arena.providers import ProviderError

        raise ProviderError("LM Studio is not reachable")

    monkeypatch.setattr(cli, "optimize_requirement", boom)

    code = cli.main(
        [
            "requirement",
            "--provider",
            "lm-studio",
            "--requirement",
            "The game should check who wins.",
            "--context",
            "Browser tic tac toe",
        ]
    )

    captured = capsys.readouterr()
    assert code == 1
    assert "Provider error: LM Studio is not reachable" in captured.err
    assert "Traceback" not in captured.err


def test_cli_json_includes_full_match_audit(capsys):
    code = cli.main(
        [
            "optimize",
            "--input",
            "The game should check who wins.",
            "--context",
            "Browser tic tac toe for two players.",
            "--variations",
            "2",
            "--min-matches",
            "1",
            "--seed",
            "12",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)

    assert code == 0
    assert len(payload["matches"]) == 1
    assert payload["matches"][0]["judge"]
