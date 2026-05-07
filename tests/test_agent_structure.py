"""Static checks that the agent topology and config wiring stay intact.

These tests do not call any GCP API; they validate that imports resolve,
sub-agents are wired, and tools have the expected configuration. Run
locally with ``pytest`` after ``pip install -e .[dev]``.
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture(autouse=True)
def _stub_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    monkeypatch.setenv("AGENT_STAGING_BUCKET", "gs://test-bucket")
    monkeypatch.setenv("INSIGHTS_AGENT_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("BQ_PROJECT_ID", "test-project")
    # Ensure ADC isn't required for this static test.
    os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)


def test_settings_load() -> None:
    from insights_agent.config import Settings

    s = Settings()
    assert s.project == "test-project"
    assert s.location == "us-central1"
    assert s.staging_bucket == "gs://test-bucket"
    assert s.model == "gemini-2.5-flash"


def test_root_agent_topology(monkeypatch: pytest.MonkeyPatch) -> None:
    # Avoid touching real ADC during import of the BigQuery sub-agent.
    import google.auth

    monkeypatch.setattr(
        google.auth, "default", lambda scopes=None: (object(), "test-project")
    )

    # Reload to pick up the patched ADC.
    import importlib

    import insights_agent.agent as agent_module

    importlib.reload(agent_module)

    root = agent_module.root_agent
    assert root.name == "insights_coordinator"
    sub_names = {sa.name for sa in root.sub_agents}
    assert sub_names == {"bigquery_analyst", "web_researcher"}


def test_bigquery_toolset_is_read_only(monkeypatch: pytest.MonkeyPatch) -> None:
    import google.auth

    monkeypatch.setattr(
        google.auth, "default", lambda scopes=None: (object(), "test-project")
    )

    from google.adk.tools.bigquery.config import WriteMode

    from insights_agent.sub_agents.bigquery_agent import build_bigquery_agent

    bq = build_bigquery_agent()
    toolset = bq.tools[0]
    assert toolset._tool_config.write_mode == WriteMode.BLOCKED  # type: ignore[attr-defined]
