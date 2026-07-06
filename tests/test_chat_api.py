"""API tests for POST /chat and /chat/stream.

Focuses on the HTTP layer -- structured JSON, conversation history, session ids,
streaming, and error handling -- using lightweight test-double models (the agent
internals are covered by tests/test_agent.py). The ``get_chat_service`` dependency
is overridden so no live LLM or heavy services are needed.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from app.agent.graph import build_agent
from app.api.dependencies import get_chat_service
from app.main import create_app
from app.services import ChatService
from app.services.exceptions import MachineNotFoundError


# ---- test-double chat models ----
class EchoModel:
    """Answers by echoing how many human turns it has seen (proves history)."""

    def bind_tools(self, tools: list) -> "EchoModel":
        return self

    async def ainvoke(self, messages: list) -> AIMessage:
        human = [m for m in messages if isinstance(m, HumanMessage)]
        return AIMessage(content=f"seen {len(human)} human message(s)")


class ToolThenAnswerModel:
    """Calls a tool once, then answers -- exercises tool_calls + streaming."""

    def __init__(self) -> None:
        self._n = 0

    def bind_tools(self, tools: list) -> "ToolThenAnswerModel":
        return self

    async def ainvoke(self, messages: list) -> AIMessage:
        self._n += 1
        if self._n == 1:
            return AIMessage(content="", tool_calls=[{"name": "ping", "args": {"x": "hi"}, "id": "c1"}])
        return AIMessage(content="pong complete")


class FailingModel:
    """Raises a domain error to exercise the structured error handler."""

    def bind_tools(self, tools: list) -> "FailingModel":
        return self

    async def ainvoke(self, messages: list) -> AIMessage:
        raise MachineNotFoundError(42)


async def _ping(x: str) -> str:
    return f"pong:{x}"


def _client(model, tools=None) -> TestClient:
    agent = build_agent(model, tools or [])
    service = ChatService(agent)
    app = create_app()
    app.dependency_overrides[get_chat_service] = lambda: service
    return TestClient(app)


@pytest.fixture
def echo_client() -> Iterator[TestClient]:
    with _client(EchoModel()) as client:
        yield client


def test_chat_returns_structured_json(echo_client: TestClient) -> None:
    resp = echo_client.post("/chat", json={"message": "hello"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {"session_id", "answer", "tool_calls", "message_count"}
    assert body["answer"] == "seen 1 human message(s)"
    assert body["session_id"]
    assert body["message_count"] == 2  # human + ai


def test_new_session_id_generated(echo_client: TestClient) -> None:
    a = echo_client.post("/chat", json={"message": "hi"}).json()["session_id"]
    b = echo_client.post("/chat", json={"message": "hi"}).json()["session_id"]
    assert a and b and a != b  # each omitted-id request starts a new session


def test_conversation_history_persists(echo_client: TestClient) -> None:
    first = echo_client.post("/chat", json={"message": "one"}).json()
    sid = first["session_id"]
    second = echo_client.post("/chat", json={"message": "two", "session_id": sid}).json()
    assert second["session_id"] == sid
    # The model now sees both human turns, and history has grown.
    assert second["answer"] == "seen 2 human message(s)"
    assert second["message_count"] == 4


def test_tool_calls_reported() -> None:
    tool = StructuredTool.from_function(coroutine=_ping, name="ping", description="ping")
    with _client(ToolThenAnswerModel(), [tool]) as client:
        body = client.post("/chat", json={"message": "do it"}).json()
        assert body["answer"] == "pong complete"
        assert [tc["name"] for tc in body["tool_calls"]] == ["ping"]


def test_empty_message_rejected(echo_client: TestClient) -> None:
    resp = echo_client.post("/chat", json={"message": ""})
    assert resp.status_code == 422  # pydantic validation


def test_domain_error_returns_structured_json() -> None:
    with _client(FailingModel()) as client:
        resp = client.post("/chat", json={"message": "break"})
        assert resp.status_code == 404
        body = resp.json()
        assert body["error"] == "MachineNotFoundError"
        assert "42" in body["detail"]


def test_streaming_emits_events() -> None:
    tool = StructuredTool.from_function(coroutine=_ping, name="ping", description="ping")
    with _client(ToolThenAnswerModel(), [tool]) as client:
        resp = client.post("/chat/stream", json={"message": "go"})
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")

        events = [
            json.loads(line[len("data: "):])
            for line in resp.text.splitlines()
            if line.startswith("data: ") and not line.endswith("[DONE]")
        ]
        types = [e["type"] for e in events]
        assert types[0] == "session"
        assert "tool_call" in types
        assert "tool_result" in types
        assert types[-1] == "done"
        assert resp.text.strip().endswith("data: [DONE]")
