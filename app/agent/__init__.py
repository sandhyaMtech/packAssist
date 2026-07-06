"""LangGraph agent package.

Orchestrates the PackAssist tools (machine data, RAG manuals, ML prediction,
maintenance actions) into a single reasoning loop. See docs/MODULE_6.md for the
node/edge/state design and example conversations.
"""

from app.agent.graph import build_agent
from app.agent.tools import ToolDependencies, build_tools

__all__ = ["build_agent", "build_tools", "ToolDependencies"]
