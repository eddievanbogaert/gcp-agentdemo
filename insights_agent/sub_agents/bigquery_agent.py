"""BigQuery analyst sub-agent.

Wraps the managed ADK BigQuery toolset in read-only mode and exposes it as
an ``LlmAgent`` named ``bigquery_analyst`` for the coordinator to delegate
to. The toolset uses Application Default Credentials when running locally
or on Agent Runtime; for end-user OAuth scenarios in Gemini Enterprise see
the README.
"""

from __future__ import annotations

import logging

import google.auth
from google.adk.agents import LlmAgent
from google.adk.tools.bigquery import BigQueryCredentialsConfig, BigQueryToolset
from google.adk.tools.bigquery.config import BigQueryToolConfig, WriteMode

from insights_agent.config import get_settings
from insights_agent.prompts import BIGQUERY_AGENT_INSTRUCTION

logger = logging.getLogger(__name__)


def _build_toolset() -> BigQueryToolset:
    """Return a read-only BigQuery toolset bound to the configured project."""
    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    creds_config = BigQueryCredentialsConfig(credentials=credentials)
    tool_config = BigQueryToolConfig(write_mode=WriteMode.BLOCKED)
    logger.info(
        "Initializing BigQuery toolset",
        extra={"ctx_write_mode": "BLOCKED"},
    )
    return BigQueryToolset(
        credentials_config=creds_config,
        bigquery_tool_config=tool_config,
    )


def build_bigquery_agent() -> LlmAgent:
    """Construct the BigQuery analyst sub-agent."""
    settings = get_settings()
    return LlmAgent(
        name="bigquery_analyst",
        model=settings.model,
        description=(
            "Answers precise data questions by querying BigQuery. Use for "
            "counts, aggregates, trends, top-N, and time-series."
        ),
        instruction=BIGQUERY_AGENT_INSTRUCTION,
        tools=[_build_toolset()],
    )
