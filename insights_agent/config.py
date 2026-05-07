"""Configuration loaded from environment variables.

Centralizing config in a single ``Settings`` object keeps the agent code free
of ``os.getenv`` calls and makes it easy for downstream forks to override
values for a specific use case.
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class Settings(BaseModel):
    """Runtime settings for the insights agent."""

    project: str = Field(default_factory=lambda: os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
    location: str = Field(
        default_factory=lambda: os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
    )
    staging_bucket: str = Field(
        default_factory=lambda: os.environ.get("AGENT_STAGING_BUCKET", "")
    )
    model: str = Field(
        default_factory=lambda: os.environ.get("INSIGHTS_AGENT_MODEL", "gemini-2.5-flash")
    )

    bq_project: str = Field(
        default_factory=lambda: os.environ.get("BQ_PROJECT_ID")
        or os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    )
    bq_allowed_datasets: tuple[str, ...] = Field(
        default_factory=lambda: tuple(
            d.strip()
            for d in os.environ.get("BQ_ALLOWED_DATASETS", "").split(",")
            if d.strip()
        )
    )

    log_level: str = Field(default_factory=lambda: os.environ.get("LOG_LEVEL", "INFO"))

    agent_engine_resource_name: str = Field(
        default_factory=lambda: os.environ.get("AGENT_ENGINE_RESOURCE_NAME", "")
    )

    def require_deployment_fields(self) -> None:
        missing = [
            name
            for name, value in {
                "GOOGLE_CLOUD_PROJECT": self.project,
                "GOOGLE_CLOUD_LOCATION": self.location,
                "AGENT_STAGING_BUCKET": self.staging_bucket,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError(
                "Missing required environment variables for deployment: " + ", ".join(missing)
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
