"""Local end-to-end run against a real Gemini model.

This test is gated behind the ``RUN_LIVE_TESTS=1`` env var so unit-test
runs in CI don't burn API quota. Set ADC (``gcloud auth
application-default login``) and the project env vars before running:

    RUN_LIVE_TESTS=1 pytest tests/test_local_run.py -s
"""

from __future__ import annotations

import os

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE_TESTS") != "1",
    reason="Set RUN_LIVE_TESTS=1 to run live model tests.",
)


@pytest.mark.asyncio
async def test_coordinator_handles_pure_search_question() -> None:
    """Coordinator should answer a non-data question via the search sub-agent."""
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    from insights_agent.agent import root_agent

    runner = InMemoryRunner(agent=root_agent, app_name="insights-agent-test")
    session = await runner.session_service.create_session(
        app_name="insights-agent-test", user_id="local-test"
    )

    final_text = ""
    async for event in runner.run_async(
        user_id="local-test",
        session_id=session.id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text="What does GA4 stand for? Answer in one sentence.")],
        ),
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(p.text or "" for p in event.content.parts)

    assert final_text, "Coordinator returned no final response"
    assert "Google Analytics" in final_text or "analytics" in final_text.lower()
