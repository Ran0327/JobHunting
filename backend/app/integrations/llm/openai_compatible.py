import json
from collections.abc import AsyncIterator

import httpx

from app.core.config import get_settings
from app.core.errors import AppError
from app.integrations.llm.base import ChatMessage

settings = get_settings()


class OpenAICompatibleProvider:
    async def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "jobhunting-backend/0.1",
        }
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        if session_id:
            headers["x-opencode-session"] = session_id

        payload = {
            "model": settings.llm_model,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in messages
            ],
            "stream": True,
            "max_tokens": settings.llm_max_tokens,
        }
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                async with client.stream(
                    "POST", url, headers=headers, json=payload
                ) as response:
                    if response.status_code >= 400:
                        raise AppError(
                            "模型服务返回错误",
                            code="AI_UPSTREAM_ERROR",
                        )
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if not data or data == "[DONE]":
                            continue
                        try:
                            event = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        choices = event.get("choices") or []
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}
                        content = delta.get("content") or delta.get("reasoning_content")
                        if content:
                            yield content
        except AppError:
            raise
        except httpx.HTTPError as exc:
            raise AppError("模型服务暂时不可用", code="AI_UPSTREAM_ERROR") from exc
