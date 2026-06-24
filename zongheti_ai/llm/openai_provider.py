"""OpenAI 兼容 LLM 提供商（支持硅基流动等第三方 OpenAI 兼容服务）。"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from zongheti_ai.config import settings


def get_openai_llm() -> ChatOpenAI:
    """创建 OpenAI 兼容 LLM 实例。"""
    kwargs = {
        "model": settings.LLM_MODEL,
        "api_key": settings.OPENAI_API_KEY,
        "temperature": 0.7,
    }
    if settings.OPENAI_BASE_URL:
        kwargs["base_url"] = settings.OPENAI_BASE_URL

    return ChatOpenAI(**kwargs)