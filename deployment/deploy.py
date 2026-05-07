"""Deploy the insights agent to Agent Runtime.

Usage:
    python -m deployment.deploy create
    python -m deployment.deploy update --resource-name <full-resource-name>
    python -m deployment.deploy delete --resource-name <full-resource-name>
    python -m deployment.deploy list

The script wraps ``vertexai.agent_engines`` so the deployment lifecycle
can be driven from CI without the ADK CLI.
"""

from __future__ import annotations

import argparse
import logging
import pathlib
import sys

import vertexai
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp

from insights_agent.agent import root_agent
from insights_agent.config import get_settings
from insights_agent.logging_setup import configure_logging

logger = logging.getLogger(__name__)

# Pinned to the runtime requirements shipped with the agent. Keep in sync
# with requirements.txt.
RUNTIME_REQUIREMENTS = [
    "google-adk>=1.32.0",
    "google-cloud-aiplatform[agent_engines,adk]>=1.141.0",
    "google-cloud-bigquery>=3.25.0",
    "google-auth>=2.35.0",
    "pydantic>=2.8",
    "python-dotenv>=1.0.1",
]

# Files that travel with the agent into Agent Runtime so it can import the
# package after deserialization.
EXTRA_PACKAGES = ["insights_agent"]

DISPLAY_NAME = "insights-agent"
DESCRIPTION = (
    "ADK starter agent that analyzes BigQuery data and enriches answers "
    "with web search."
)


def _init_vertex() -> None:
    settings = get_settings()
    settings.require_deployment_fields()
    vertexai.init(
        project=settings.project,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )
    logger.info(
        "Initialized Vertex AI",
        extra={
            "ctx_project": settings.project,
            "ctx_location": settings.location,
            "ctx_staging_bucket": settings.staging_bucket,
        },
    )


def _build_app() -> AdkApp:
    return AdkApp(agent=root_agent, enable_tracing=True)


def cmd_create(_: argparse.Namespace) -> None:
    _init_vertex()
    app = _build_app()
    logger.info("Submitting agent_engines.create — this may take several minutes")
    remote = agent_engines.create(
        agent_engine=app,
        display_name=DISPLAY_NAME,
        description=DESCRIPTION,
        requirements=RUNTIME_REQUIREMENTS,
        extra_packages=EXTRA_PACKAGES,
    )
    print(f"Resource name: {remote.resource_name}")
    _persist_resource_name(remote.resource_name)


def cmd_update(args: argparse.Namespace) -> None:
    _init_vertex()
    app = _build_app()
    logger.info("Updating %s", args.resource_name)
    remote = agent_engines.update(
        resource_name=args.resource_name,
        agent_engine=app,
        requirements=RUNTIME_REQUIREMENTS,
        extra_packages=EXTRA_PACKAGES,
    )
    print(f"Updated: {remote.resource_name}")


def cmd_delete(args: argparse.Namespace) -> None:
    _init_vertex()
    logger.info("Deleting %s", args.resource_name)
    agent_engines.delete(resource_name=args.resource_name, force=True)
    print("Deleted.")


def cmd_list(_: argparse.Namespace) -> None:
    _init_vertex()
    for engine in agent_engines.list():
        print(f"{engine.resource_name}\t{engine.display_name}")


def _persist_resource_name(resource_name: str) -> None:
    """Append the resource name to .env so subsequent scripts can find it."""
    env_path = pathlib.Path(".env")
    if not env_path.exists():
        return
    lines = env_path.read_text().splitlines()
    out = [line for line in lines if not line.startswith("AGENT_ENGINE_RESOURCE_NAME=")]
    out.append(f"AGENT_ENGINE_RESOURCE_NAME={resource_name}")
    env_path.write_text("\n".join(out) + "\n")


def main(argv: list[str] | None = None) -> int:
    configure_logging(get_settings().log_level)

    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("create").set_defaults(func=cmd_create)

    update = sub.add_parser("update")
    update.add_argument("--resource-name", required=True)
    update.set_defaults(func=cmd_update)

    delete = sub.add_parser("delete")
    delete.add_argument("--resource-name", required=True)
    delete.set_defaults(func=cmd_delete)

    sub.add_parser("list").set_defaults(func=cmd_list)

    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
