from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class ChatMessage:
    role: str
    content: str


class LLMProvider(Protocol):
    def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]: ...
