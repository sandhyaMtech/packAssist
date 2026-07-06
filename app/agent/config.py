"""Agent configuration."""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Provider = Literal["groq", "anthropic"]


class AgentSettings(BaseSettings):
    """Validated agent configuration (env prefix ``AGENT_``)."""

    model_config = SettingsConfigDict(
        env_prefix="AGENT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM provider. Defaults to Groq, whose API has a free tier and supports the
    # tool-calling the agent needs. Set AGENT_PROVIDER=anthropic to use Claude.
    provider: Provider = Field(default="groq")
    # LLM model string (provider-specific). The default is a Groq tool-use model;
    # override via AGENT_MODEL_NAME if Groq's catalogue changes.
    model_name: str = Field(default="llama-3.3-70b-versatile")
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)

    # Safety valve: max agent<->tools loops before the graph force-stops.
    max_iterations: int = Field(default=8, ge=1)
    # LangGraph hard recursion limit (super-set of max_iterations).
    recursion_limit: int = Field(default=25, ge=1)


def get_agent_settings() -> AgentSettings:
    return AgentSettings()
