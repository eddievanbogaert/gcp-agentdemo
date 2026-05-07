"""Web research sub-agent.

ADK's ``google_search`` is a built-in tool that, on agents prior to v1.16,
could not be combined with custom function tools on the same agent. We
follow the multi-agent pattern recommended in the ADK docs and isolate it
inside its own sub-agent. The coordinator delegates to it via AgentTool /
sub-agent transfer, which keeps the topology compatible across ADK
versions.
"""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.adk.tools import google_search

from insights_agent.config import get_settings
from insights_agent.prompts import WEB_RESEARCHER_INSTRUCTION


def build_search_agent() -> LlmAgent:
    settings = get_settings()
    return LlmAgent(
        name="web_researcher",
        model=settings.model,
        description=(
            "Performs Google Search to gather external context, definitions, "
            "benchmarks, and recent news to enrich BigQuery findings."
        ),
        instruction=WEB_RESEARCHER_INSTRUCTION,
        tools=[google_search],
    )
