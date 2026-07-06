"""Agent graph state.

The state is intentionally minimal: a running list of chat messages. The
``add_messages`` reducer means each node returns only the *new* messages it
produced and LangGraph appends them (and de-duplicates by id), so nodes never
have to copy the whole history. Everything the agent needs to decide its next
step -- the user question, prior tool calls, and tool results -- lives in this
one conversation list, which keeps the graph easy to reason about and to persist
with a checkpointer later.
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state threaded through every node."""

    messages: Annotated[list[BaseMessage], add_messages]
