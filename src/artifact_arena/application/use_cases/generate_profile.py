from __future__ import annotations

from ...artifacts import ArtifactProfile, generate_artifact_profile, profile_from_mapping
from ...ports.llm_client import LlmClient as ChatJsonClient


class GenerateProfileUseCase:
    def __init__(self, client: ChatJsonClient | None = None) -> None:
        self._client = client

    def execute(self, artifact_id: str, description: str) -> ArtifactProfile:
        if self._client is None:
            return generate_artifact_profile(artifact_id, description)
        prompt = f"""Create an artifact profile for id: {artifact_id}
Description: {description}

Return a JSON object with exactly these fields:
id, name, description, primary_purpose, primary_audience, secondary_audience, global_prefer, global_penalize, candidate_strategies, evaluator_personas.

Rules:
- candidate_strategies must be a non-empty list of objects with id and description.
- evaluator_personas must be a non-empty list of objects with id, name, goal, prefer, penalize.
- prefer and penalize must be lists of strings.
- Include a semantic_fidelity evaluator unless inappropriate.
- Keep it generic for this artifact type; do not hardcode one example domain."""
        data = self._client.chat_json(
            [
                {
                    "role": "system",
                    "content": "You generate strict JSON artifact profile objects for artifact-arena. Return JSON only. No markdown, no explanation.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return profile_from_mapping(data)
