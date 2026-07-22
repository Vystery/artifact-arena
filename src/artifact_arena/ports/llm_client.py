from __future__ import annotations

from typing import Any, Protocol


class LlmClient(Protocol):
    def chat_json(self, messages: list[dict[str, str]], temperature: float = 0.2) -> dict[str, Any]: ...
