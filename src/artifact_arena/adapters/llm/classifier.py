from __future__ import annotations

from ...artifacts import list_builtin_artifact_profiles, load_artifact_profile
from ...classification_types import ArtifactNeed
from ...ports.llm_client import LlmClient as ChatJsonClient
from ...provider_errors import ProviderError
from .parsing import extract_json_object


class LlmArtifactClassifier:
    def __init__(self, client: ChatJsonClient) -> None:
        self._client = client

    def classify(
        self,
        input_text: str,
        context: str,
        available_profiles: set[str] | None = None,
    ) -> list[ArtifactNeed]:
        available_profiles = available_profiles or set(list_builtin_artifact_profiles())
        profiles = _available_profile_summaries(available_profiles)
        response = self._client.chat_json(
            [
                {
                    "role": "system",
                    "content": ("You classify which artifact profiles a goal needs. Return strict JSON only. Do not wrap JSON in markdown."),
                },
                {
                    "role": "user",
                    "content": f"""
Classify the artifact profiles needed for this goal.

Goal:
{input_text}

Context:
{context}

Available artifact profiles:
{profiles}

Return strict JSON with this exact shape:
{{
  "needed_artifacts": [
    {{"id": "prd", "reason": "short reason"}},
    {{"id": "test_plan", "reason": "short reason"}}
  ]
}}

Rules:
- Only include artifact profile ids that are relevant to the goal.
- Prefer the most specific profiles first.
- Use the provided profile ids only.
- If no specialized profile is needed, return an empty list.
""".strip(),
                },
            ],
            temperature=0.0,
        )
        return _parse_classification_response(response, available_profiles)


def classify_with_llm(
    input_text: str,
    context: str,
    client: ChatJsonClient,
    available_profiles: set[str] | None = None,
) -> list[ArtifactNeed]:
    return LlmArtifactClassifier(client).classify(input_text, context, available_profiles)


def build_llm_classifier(client: ChatJsonClient) -> LlmArtifactClassifier:
    return LlmArtifactClassifier(client)


def _available_profile_summaries(available_profiles: set[str]) -> str:
    summaries: list[str] = []
    for profile_id in sorted(available_profiles):
        try:
            profile = load_artifact_profile(profile_id)
        except Exception:
            summaries.append(f"- {profile_id}")
            continue
        summaries.append(f"- {profile.id}: {profile.description}")
    return "\n".join(summaries)


def _parse_classification_response(
    data: dict[str, object],
    available_profiles: set[str],
) -> list[ArtifactNeed]:
    payload = data
    if "needed_artifacts" not in payload:
        payload = extract_json_object(str(data))
    raw_needs = payload.get("needed_artifacts")
    if not isinstance(raw_needs, list):
        raise ProviderError("Classifier response must contain a 'needed_artifacts' list")

    needs: list[ArtifactNeed] = []
    for item in raw_needs:
        if not isinstance(item, dict):
            raise ProviderError("Each classified artifact must be an object")
        artifact_id = item.get("id")
        reason = item.get("reason")
        if not isinstance(artifact_id, str) or not artifact_id.strip():
            raise ProviderError("Each classified artifact must include a non-empty id")
        if not isinstance(reason, str) or not reason.strip():
            reason = "No reason provided."
        needs.append(ArtifactNeed(id=artifact_id.strip(), reason=reason.strip(), exists=artifact_id.strip() in available_profiles))
    return needs
