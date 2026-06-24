"""Ollama 本地模型 LLM 提供商。"""

from __future__ import annotations

from langchain_ollama import ChatOllama

from zongheti_ai.config import settings


def get_ollama_llm() -> ChatOllama:
    """创建 Ollama LLM 实例。"""
    return ChatOllama(
        model=settings.LLM_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
        temperature=0.7,
    )