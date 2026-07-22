from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RunConfig:
    provider: str = "heuristic"
    base_url: str = "http://localhost:1234/v1"
    model: str = "gemma-4-e4b"
    api_key: str | None = None
    temperature: float = 0.7
    judge_temperature: float = 0.2
    timeout: int = 120
    retries: int = 2
    artifact: str = "prd"
    artifact_file: str | None = None
    variations: int = 10
    min_matches: int = 20
    seed: int = 7
