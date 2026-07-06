"""The LangGraph reasoning graph.

Nodes
-----
* ``agent``  -- calls the tool-bound LLM on the conversation so far and appends
  its reply (which may contain tool calls).
* ``tools``  -- executes every tool call in the latest agent message and appends
  one ToolMessage per call. All tool errors are caught here and returned as
  error ToolMessages so a failure never crashes the graph -- the model sees the
  error and can recover.

Edges
-----
* START -> agent
* agent -> (conditional ``route``) -> tools | END
* tools -> agent  (loop)

The conditional edge is the core of tool selection: after the LLM speaks, if its
message contains tool calls we go to ``tools`` and loop back; otherwise the reply
is the final answer and we stop. A max-iteration guard bounds the loop.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, BaseMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph

from app.agent.llm import SYSTEM_PROMPT, ChatModel
from app.agent.state import AgentState
from app.core.logging import get_logger

logger = get_logger(__name__)


def build_agent(
    model: ChatModel,
    tools: list[BaseTool],
    *,
    system_prompt: str = SYSTEM_PROMPT,
    max_iterations: int = 8,
):
    """Compile and return the agent graph.

    Args:
        model: A tool-calling chat model (production ChatAnthropic or a test double).
        tools: The LangChain tools the agent may call.
        system_prompt: The instruction prepended on every LLM turn.
        max_iterations: Safety cap on agent<->tools loops.
    """
    bound_model = model.bind_tools(tools)
    tools_by_name = {tool.name: tool for tool in tools}

    async def agent_node(state: AgentState) -> dict[str, list[BaseMessage]]:
        """Ask the LLM for the next step given the conversation so far."""
        messages = [SystemMessage(content=system_prompt), *state["messages"]]
        response = await bound_model.ainvoke(messages)
        return {"messages": [response]}

    async def tools_node(state: AgentState) -> dict[str, list[BaseMessage]]:
        """Execute the tool calls from the latest agent message."""
        last = state["messages"][-1]
        results: list[BaseMessage] = []
        for call in getattr(last, "tool_calls", []) or []:
            name, args, call_id = call["name"], call["args"], call["id"]
            tool = tools_by_name.get(name)
            if tool is None:
                results.append(
                    ToolMessage(
                        content=f"ERROR: unknown tool '{name}'.",
                        tool_call_id=call_id,
                        status="error",
                    )
                )
                continue
            try:
                output = await tool.ainvoke(args)
                results.append(ToolMessage(content=str(output), tool_call_id=call_id))
            except Exception as exc:  # noqa: BLE001 - surface any tool failure to the LLM
                logger.warning("agent.tool_error", tool=name, error=str(exc))
                results.append(
                    ToolMessage(
                        content=f"ERROR calling {name}: {exc}",
                        tool_call_id=call_id,
                        status="error",
                    )
                )
        return {"messages": results}

    def route(state: AgentState) -> str:
        """Decide whether to run tools or finish."""
        messages = state["messages"]
        last = messages[-1]
        # Safety valve: stop looping after too many agent turns.
        agent_turns = sum(1 for m in messages if isinstance(m, AIMessage))
        if agent_turns >= max_iterations:
            logger.warning("agent.max_iterations_reached", turns=agent_turns)
            return END
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tools_node)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()
