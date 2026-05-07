"""Structured logging helpers.

When the agent runs inside Agent Runtime, stdout is captured into Cloud
Logging automatically. We just need a JSON-friendly formatter so logs are
queryable in Logs Explorer.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        for key, value in record.__dict__.items():
            if key.startswith("ctx_"):
                payload[key[4:]] = value
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Attach a JSON formatter to the root logger. Idempotent."""
    root = logging.getLogger()
    root.setLevel(level.upper())

    if any(getattr(h, "_insights_agent", False) for h in root.handlers):
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler._insights_agent = True  # type: ignore[attr-defined]
    root.addHandler(handler)
