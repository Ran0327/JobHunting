from collections.abc import AsyncIterator

from app.integrations.llm.base import ChatMessage


class MockLLMProvider:
    async def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]:
        last = next(
            (message.content for message in reversed(messages) if message.role == "user"),
            "",
        )
        reply = (
            "这是开发环境的模拟回复。"
            f"你刚才说的是：{last[:80]}。"
            "接入正式模型后，这里会返回真实的流式结果。"
        )
        for index in range(0, len(reply), 8):
            yield reply[index : index + 8]
