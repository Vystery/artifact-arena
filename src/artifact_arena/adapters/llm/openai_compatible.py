from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ...config import RunConfig
from ...provider_errors import ProviderError
from .parsing import extract_json_object


@dataclass
class OpenAICompatibleClient:
    base_url: str
    model: str
    api_key: str | None = None
    timeout: int = 120
    retries: int = 2
    post_json: Callable[[str, dict[str, Any], dict[str, str], int], dict[str, Any]] | None = None

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        if self.api_key is None:
            self.api_key = os.getenv("OPENAI_API_KEY", "dummy")
        if self.post_json is None:
            self.post_json = _post_json

    def _post_json(self) -> Callable[[str, dict[str, Any], dict[str, str], int], dict[str, Any]]:
        return self.post_json or _post_json

    def chat_text(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        data = self._request_with_retries(payload, headers)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("OpenAI-compatible response did not include choices[0].message.content") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("OpenAI-compatible response content was empty")
        return content

    def _request_with_retries(
        self,
        payload: dict[str, Any],
        headers: dict[str, str],
    ) -> dict[str, Any]:
        last_error: ProviderError | None = None
        for attempt in range(self.retries + 1):
            try:
                return self._post_json()(f"{self.base_url}/chat/completions", payload, headers, self.timeout)
            except ProviderError as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(0.25 * (2**attempt))
        raise last_error or ProviderError("OpenAI-compatible request failed")

    def chat_json(self, messages: list[dict[str, str]], temperature: float = 0.2) -> dict[str, Any]:
        return extract_json_object(self.chat_text(messages, temperature=temperature))


def build_openai_compatible_client(config: RunConfig) -> OpenAICompatibleClient:
    return OpenAICompatibleClient(
        base_url=config.base_url,
        model=config.model,
        api_key=config.api_key,
        timeout=config.timeout,
        retries=config.retries,
    )


def build_local_lm_studio_client(
    model: str,
    base_url: str = "http://localhost:1234/v1",
    api_key: str | None = None,
    timeout: int = 120,
    retries: int = 2,
) -> OpenAICompatibleClient:
    return OpenAICompatibleClient(
        base_url=base_url,
        model=model,
        api_key=api_key or os.getenv("LM_STUDIO_API_KEY", "dummy"),
        timeout=timeout,
        retries=retries,
    )


def build_lm_studio_client(config: RunConfig) -> OpenAICompatibleClient:
    return build_local_lm_studio_client(
        model=config.model,
        base_url=config.base_url,
        api_key=config.api_key,
        timeout=config.timeout,
        retries=config.retries,
    )


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise ProviderError(f"OpenAI-compatible request failed: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProviderError("OpenAI-compatible response was not JSON") from exc
    if not isinstance(data, dict):
        raise ProviderError("OpenAI-compatible response was not a JSON object")
    return data
