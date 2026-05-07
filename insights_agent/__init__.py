"""Insights agent package.

Exposes ``root_agent`` so the ADK CLI (``adk web`` / ``adk run``) and Agent
Runtime can discover the entry point via the ``insights_agent`` module.
"""

from insights_agent.agent import root_agent

__all__ = ["root_agent"]
