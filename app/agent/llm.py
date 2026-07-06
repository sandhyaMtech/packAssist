"""LLM abstraction and system prompt for the agent.

The graph depends on the small ``ChatModel`` protocol (``bind_tools`` + async
``ainvoke``), NOT on a concrete provider. This lets production plug in a live
provider (Groq by default, or Anthropic) while tests inject a deterministic
scripted model -- the graph code is identical either way.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from langchain_core.messages import BaseMessage

if TYPE_CHECKING:
    from app.agent.config import AgentSettings

SYSTEM_PROMPT = (
    "You are PackAssist, an AI copilot for packaging shop-floor operators. "
    "Answer questions about machines, production jobs, and maintenance using the "
    "provided tools -- never guess factual details you can look up.\n\n"
    "Tool-selection guidance:\n"
    "- For live machine status, sensors, or job queues, call the machine-data tools.\n"
    "- For failure/risk questions ('will X fail?', 'what's risky?'), call "
    "predict_failure_risk (the ML model).\n"
    "- For how-to, troubleshooting, fault codes, or procedures, call search_manuals "
    "(the manual knowledge base) and cite the source manual.\n"
    "- To act on maintenance (open/assign/close work orders), call the maintenance "
    "tools. Confirm the machine/ticket exists first when it matters.\n\n"
    "Chain tools when needed (e.g. predict risk, then look up the manual, then open "
    "a work order). If a tool returns an error, explain it and try an alternative "
    "or ask for clarification. Keep final answers concise and actionable, and cite "
    "manual sources when you used them."
)


@runtime_checkable
class ChatModel(Protocol):
    """Structural type for a tool-calling chat model."""

    def bind_tools(self, tools: list[Any]) -> ChatModel: ...

    async def ainvoke(self, messages: list[BaseMessage]) -> BaseMessage: ...


def build_chat_model(settings: AgentSettings) -> ChatModel:
    """Construct the production chat model for the configured provider.

    Defaults to **Groq** (free API tier). Set ``AGENT_PROVIDER=anthropic`` to use
    Claude instead. Provider SDKs are imported lazily so the agent package imports
    without them installed (tests use a scripted model instead).
    """
    provider = settings.provider.lower()

    if provider == "groq":
        try:
            from langchain_groq import ChatGroq
        except ImportError as exc:  # pragma: no cover - exercised only in prod
            raise RuntimeError(
                "langchain-groq is required for the Groq provider. Install it "
                "(pip install langchain-groq) and set GROQ_API_KEY."
            ) from exc
        return ChatGroq(  # type: ignore[return-value]
            model=settings.model_name,
            temperature=settings.temperature,
        )

    if provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:  # pragma: no cover - exercised only in prod
            raise RuntimeError(
                "langchain-anthropic is required for the Anthropic provider. "
                "Install it (pip install langchain-anthropic) and set ANTHROPIC_API_KEY."
            ) from exc
        return ChatAnthropic(  # type: ignore[return-value]
            model=settings.model_name,
            temperature=settings.temperature,
        )

    raise RuntimeError(
        f"Unknown AGENT_PROVIDER '{settings.provider}'. Use 'groq' or 'anthropic'."
    )
