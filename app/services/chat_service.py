"""Chat service: wraps the compiled LangGraph agent for the HTTP layer.

Responsibilities:
- own the session store and generate/resolve session ids,
- thread each session's conversation history into the agent and persist the
  updated history,
- expose both a request/response ``chat`` and a streaming ``stream_chat`` that
  emits the agent's steps as they happen.

It is transport-agnostic (no FastAPI imports) and depends on an already-compiled
agent, so tests can inject an agent built from a scripted model + seeded services.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

from app.api.session_store import SessionStore
from app.core.logging import get_logger
from app.schemas.chat import ChatResponse, ToolCallInfo

logger = get_logger(__name__)


class ChatService:
    """Drive the agent for one session at a time, keeping history."""

    def __init__(
        self,
        agent: Any,
        *,
        session_store: SessionStore | None = None,
        recursion_limit: int = 25,
    ) -> None:
        self._agent = agent
        self._store = session_store or SessionStore()
        self._recursion_limit = recursion_limit

    def _resolve(self, session_id: str | None) -> str:
        return session_id or self._store.new_session_id()

    def _config(self) -> dict[str, Any]:
        return {"recursion_limit": self._recursion_limit}

    async def chat(self, message: str, session_id: str | None = None) -> ChatResponse:
        """Run one turn and return a structured response."""
        session_id = self._resolve(session_id)
        history = self._store.get(session_id)
        inbound: list[BaseMessage] = [*history, HumanMessage(content=message)]

        result = await self._agent.ainvoke({"messages": inbound}, config=self._config())
        messages: list[BaseMessage] = result["messages"]
        self._store.set(session_id, messages)

        new_messages = messages[len(inbound):]
        answer = self._final_answer(new_messages)
        tool_calls = self._tool_calls(new_messages)

        logger.info(
            "chat.completed",
            session_id=session_id,
            tools_used=len(tool_calls),
            message_count=len(messages),
        )
        return ChatResponse(
            session_id=session_id,
            answer=answer,
            tool_calls=tool_calls,
            message_count=len(messages),
        )

    async def stream_chat(
        self, message: str, session_id: str | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        """Run one turn and yield step events as the agent progresses.

        Yields dicts with a ``type`` of: 'session', 'tool_call', 'tool_result',
        'answer', or 'done'. The endpoint serializes these as SSE.
        """
        session_id = self._resolve(session_id)
        history = self._store.get(session_id)
        inbound: list[BaseMessage] = [*history, HumanMessage(content=message)]

        yield {"type": "session", "session_id": session_id}

        collected: list[BaseMessage] = list(inbound)
        final_answer = ""

        # stream_mode="updates" yields {node_name: {"messages": [...]}} per step.
        async for update in self._agent.astream(
            {"messages": inbound}, config=self._config(), stream_mode="updates"
        ):
            for node_output in update.values():
                for msg in node_output.get("messages", []):
                    collected.append(msg)
                    for event in self._message_events(msg):
                        if event["type"] == "answer":
                            final_answer = event["content"]
                        yield event

        self._store.set(session_id, collected)
        yield {
            "type": "done",
            "session_id": session_id,
            "answer": final_answer,
            "message_count": len(collected),
        }

    # ---- helpers -----------------------------------------------------------
    @staticmethod
    def _message_events(msg: BaseMessage) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if isinstance(msg, AIMessage):
            for call in msg.tool_calls or []:
                events.append({"type": "tool_call", "name": call["name"], "args": call["args"]})
            if not msg.tool_calls and msg.content:
                events.append({"type": "answer", "content": str(msg.content)})
        elif isinstance(msg, ToolMessage):
            events.append(
                {
                    "type": "tool_result",
                    "status": getattr(msg, "status", "success") or "success",
                    "content": str(msg.content)[:500],
                }
            )
        return events

    @staticmethod
    def _final_answer(new_messages: list[BaseMessage]) -> str:
        for msg in reversed(new_messages):
            if isinstance(msg, AIMessage) and not msg.tool_calls and msg.content:
                return str(msg.content)
        return ""

    @staticmethod
    def _tool_calls(new_messages: list[BaseMessage]) -> list[ToolCallInfo]:
        calls: list[ToolCallInfo] = []
        for msg in new_messages:
            if isinstance(msg, AIMessage):
                for call in msg.tool_calls or []:
                    calls.append(ToolCallInfo(name=call["name"], args=call["args"]))
        return calls
