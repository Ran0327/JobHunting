from functools import lru_cache

from app.core.config import get_settings
from app.integrations.llm.base import LLMProvider
from app.integrations.llm.mock import MockLLMProvider
from app.integrations.llm.openai_compatible import OpenAICompatibleProvider

settings = get_settings()


@lru_cache
def get_llm() -> LLMProvider:
    if settings.llm_provider == "mock":
        return MockLLMProvider()
    return OpenAICompatibleProvider()
