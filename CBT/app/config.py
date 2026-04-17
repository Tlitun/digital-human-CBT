from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CBT Multi-Agent Counseling Service"
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./cbt_agents.db"
    request_timeout_seconds: float = 10.0
    deepseek_api_base_url: str = Field(
        default="https://api.deepseek.com",
        description="Base URL for the DeepSeek OpenAI-compatible API.",
    )
    deepseek_api_key: str | None = Field(
        default=None,
        description="DeepSeek API key used for direct model access.",
    )
    deepseek_model_name: str = Field(
        default="deepseek-chat",
        description="Model ID used for chat completions on the DeepSeek API.",
    )
    deepseek_temperature: float = 0.2
    deepseek_max_tokens: int = 1200
    output_regeneration_attempts: int = 1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CBT_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
