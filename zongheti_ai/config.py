"""全局配置：基于 pydantic-settings，默认 mock 开箱即跑。"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────
    LLM_PROVIDER: str = "mock"  # mock | openai | ollama
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = ""  # 兼容硅基流动等第三方 OpenAI 服务
    LLM_MODEL: str = "gpt-4o-mini"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # ── 存储 ────────────────────────────────────────────
    DB_PATH: str = "data/app.db"

    # ── 产出目录 ────────────────────────────────────────
    OUTPUT_DIR: str = "outputs"

    @property
    def project_root(self) -> Path:
        """项目根目录（pyproject.toml 所在）."""
        return Path(__file__).resolve().parent.parent


settings = Settings()