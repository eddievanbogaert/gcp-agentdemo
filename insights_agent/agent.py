"""Root agent definition.

The coordinator delegates to two sub-agents:

* ``bigquery_analyst`` — runs SQL via the managed BigQuery toolset.
* ``web_researcher``  — gathers external context with Google Search.

The variable ``root_agent`` is the public entry point. Both ``adk run``
and Agent Runtime discover the agent by importing this module and reading
``root_agent``.
"""

from __future__ import annotations

import logging

from google.adk.agents import LlmAgent

from insights_agent.config import get_settings
from insights_agent.logging_setup import configure_logging
from insights_agent.prompts import coordinator_instruction
from insights_agent.sub_agents.bigquery_agent import build_bigquery_agent
from insights_agent.sub_agents.search_agent import build_search_agent

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


def build_root_agent() -> LlmAgent:
    bq_agent = build_bigquery_agent()
    search_agent = build_search_agent()

    logger.info(
        "Building coordinator agent",
        extra={
            "ctx_model": settings.model,
            "ctx_bq_project": settings.bq_project,
            "ctx_allowed_datasets": list(settings.bq_allowed_datasets),
        },
    )

    return LlmAgent(
        name="insights_coordinator",
        model=settings.model,
        description=(
            "Answers business questions by combining BigQuery analysis with "
            "web research, then synthesizing a single grounded response."
        ),
        instruction=coordinator_instruction(),
        sub_agents=[bq_agent, search_agent],
    )


root_agent = build_root_agent()
