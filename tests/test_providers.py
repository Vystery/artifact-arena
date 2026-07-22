import pytest

from artifact_arena.providers import (
    OpenAICompatibleClient,
    ProviderConfig,
    ProviderError,
    build_local_lm_studio_client,
    build_provider_client,
    extract_json_object,
    get_registered_provider_names,
    parse_candidates_response,
    parse_judge_response,
)


def test_extract_json_object_handles_code_fences_and_extra_text():
    text = 'Sure.```json\n{"winner":"A","confidence":0.8}\n```Done.'

    assert extract_json_object(text) == {"winner": "A", "confidence": 0.8}


def test_parse_candidates_response_validates_shape():
    data = parse_candidates_response(
        {
            "candidates": [
                {"generated_by": "qa", "text": "Must detect wins after every move."},
                {"generated_by": "product", "text": "Must announce the winner clearly."},
            ]
        }
    )

    assert data == [
        ("qa", "Must detect wins after every move."),
        ("product", "Must announce the winner clearly."),
    ]


def test_parse_judge_response_normalizes_winner_and_confidence():
    assert parse_judge_response(
        {
            "winner": "A",
            "confidence": 1.2,
            "rationale": "A is clearer.",
            "risks": ["verbose"],
        }
    ) == ("a", 1.0, "A is clearer. Risks: verbose")


def test_parse_judge_response_rejects_bad_winner():
    with pytest.raises(ProviderError):
        parse_judge_response({"winner": "C", "confidence": 0.5, "rationale": "no"})


def test_openai_compatible_client_builds_chat_completion_request(monkeypatch):
    captured = {}

    def fake_post_json(url, payload, headers, timeout):
        captured["url"] = url
        captured["payload"] = payload
        captured["headers"] = headers
        captured["timeout"] = timeout
        return {"choices": [{"message": {"content": '{"ok": true}'}}]}

    client = OpenAICompatibleClient(
        base_url="http://localhost:1234/v1",
        model="gemma-4-e4b",
        api_key="dummy",
        post_json=fake_post_json,
    )

    result = client.chat_json([{"role": "user", "content": "Return JSON"}], temperature=0.2)

    assert result == {"ok": True}
    assert captured["url"] == "http://localhost:1234/v1/chat/completions"
    assert captured["payload"]["model"] == "gemma-4-e4b"
    assert captured["payload"]["messages"] == [{"role": "user", "content": "Return JSON"}]
    assert captured["payload"]["temperature"] == 0.2
    assert captured["headers"]["Authorization"] == "Bearer dummy"


def test_openai_compatible_client_retries_provider_errors():
    calls = 0

    def flaky_post_json(url, payload, headers, timeout):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ProviderError("temporary failure")
        return {"choices": [{"message": {"content": '{"ok": true}'}}]}

    client = OpenAICompatibleClient(
        base_url="http://localhost:1234/v1",
        model="demo",
        api_key="dummy",
        retries=1,
        post_json=flaky_post_json,
    )

    assert client.chat_json([]) == {"ok": True}
    assert calls == 2


def test_build_local_lm_studio_client_defaults_to_localhost_and_dummy_key():
    client = build_local_lm_studio_client(model="gemma-4-e4b")

    assert client.base_url == "http://localhost:1234/v1"
    assert client.model == "gemma-4-e4b"
    assert client.api_key == "dummy"


def test_registered_provider_names_include_supported_backends():
    assert get_registered_provider_names() == ["lm-studio", "openai-compatible"]


def test_build_provider_client_uses_registered_factory():
    client = build_provider_client(
        "openai-compatible",
        ProviderConfig(base_url="http://example.com/v1", model="demo-model", api_key="secret", timeout=7),
    )

    assert client.base_url == "http://example.com/v1"
    assert client.model == "demo-model"
    assert client.api_key == "secret"
    assert client.timeout == 7
