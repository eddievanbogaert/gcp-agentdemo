"""Send a single query to a deployed agent to validate the deployment.

Usage:
    python -m deployment.smoke_remote --resource-name <full-resource-name> \\
        --query "How many rows are in dataset.table?"

Resource name defaults to ``AGENT_ENGINE_RESOURCE_NAME`` from the env.
"""

from __future__ import annotations

import argparse
import json
import sys

import vertexai
from vertexai import agent_engines

from insights_agent.config import get_settings
from insights_agent.logging_setup import configure_logging


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    settings.require_deployment_fields()

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--resource-name",
        default=settings.agent_engine_resource_name,
        help="Full Agent Runtime resource name (projects/.../reasoningEngines/...)",
    )
    parser.add_argument("--user-id", default="smoke-test-user")
    parser.add_argument("--query", required=True)
    args = parser.parse_args(argv)

    if not args.resource_name:
        parser.error("--resource-name not provided and AGENT_ENGINE_RESOURCE_NAME unset")

    vertexai.init(project=settings.project, location=settings.location)
    remote = agent_engines.get(args.resource_name)
    session = remote.create_session(user_id=args.user_id)

    for event in remote.stream_query(
        user_id=args.user_id,
        session_id=session["id"],
        message=args.query,
    ):
        print(json.dumps(event, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
