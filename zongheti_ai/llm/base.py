"""LLM 工厂：根据配置返回对应的 LLM 实例。Agent 可指定 role 以获得角色感知 Mock。"""

from __future__ import annotations

from typing import Optional

from zongheti_ai.config import settings


def get_llm(role: Optional[str] = None):
    """根据全局配置返回 LLM 实例。

    参数:
        role: Agent 角色名称，mock 模式下用于角色感知响应
    """
    provider = settings.LLM_PROVIDER

    if provider == "mock":
        from .mock_provider import MockLLM

        return MockLLM(role=role or "general")

    if provider == "openai":
        from .openai_provider import get_openai_llm

        return get_openai_llm()

    if provider == "ollama":
        from .ollama_provider import get_ollama_llm

        return get_ollama_llm()

    raise ValueError(f"未知 LLM 提供商: {provider}")