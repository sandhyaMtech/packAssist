"""Production entrypoint: run the agent against a live model and real services.

    python -m app.agent.run "Which running machines are at risk of failing?"

Requires: PostgreSQL + Qdrant up, the manuals ingested (Module 3), the model
trained (Module 5), ANTHROPIC_API_KEY set, and langchain-anthropic installed.
"""

from __future__ import annotations

import argparse
import asyncio

from langchain_core.messages import HumanMessage

from app.agent.config import get_agent_settings
from app.agent.graph import build_agent
from app.agent.llm import build_chat_model
from app.agent.tools import ToolDependencies, build_tools
from app.config.settings import get_settings
from app.core.logging import configure_logging
from app.database.session import get_database
from app.ml.config import get_ml_settings
from app.rag.pipeline import build_knowledge_service
from app.services import MachineService, MaintenanceService, PredictionService


async def run_query(query: str) -> str:
    """Run one user query through the agent and return the final answer text."""
    settings = get_settings()
    ml_settings = get_ml_settings()
    agent_settings = get_agent_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)

    database = get_database()
    database.connect()
    try:
        deps = ToolDependencies(
            machine_service=MachineService(database.session_factory),
            prediction_service=PredictionService(
                database.session_factory,
                model_path=ml_settings.model_path,
                medium_risk_threshold=ml_settings.medium_risk_threshold,
                high_risk_threshold=ml_settings.high_risk_threshold,
            ),
            knowledge_service=build_knowledge_service(),
            maintenance_service=MaintenanceService(database.session_factory),
        )
        agent = build_agent(
            build_chat_model(agent_settings),
            build_tools(deps),
            max_iterations=agent_settings.max_iterations,
        )
        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=query)]},
            config={"recursion_limit": agent_settings.recursion_limit},
        )
        return str(result["messages"][-1].content)
    finally:
        await database.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the PackAssist agent a question.")
    parser.add_argument("query", help="the operator's question")
    args = parser.parse_args()
    print(asyncio.run(run_query(args.query)))


if __name__ == "__main__":
    main()
