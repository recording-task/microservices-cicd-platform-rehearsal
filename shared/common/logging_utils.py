"""Structured logging and audit formatting helpers."""

import json
import logging
from datetime import datetime, timezone
from typing import Any


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a configured logger with a consistent format."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def format_audit_event(
    service: str,
    action: str,
    entity_id: str,
    metadata: dict[str, Any] | None = None,
) -> str:
    """Format a structured JSON audit log entry."""
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "service": service,
        "action": action,
        "entity_id": entity_id,
        "metadata": metadata or {},
    }
    return json.dumps(payload, sort_keys=True)
