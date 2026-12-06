"""
backend/logging_config.py
─────────────────────────
Structured JSON logging setup for EcoScan AI FastAPI backend.
Logs request correlation IDs, inference latency, and status codes without
storing any PII or raw image bytes.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from config import LOG_LEVEL


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects for easy parsing."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Attach optional structured extra fields
        for key in (
            "request_id",
            "method",
            "path",
            "status_code",
            "duration_ms",
            "prediction",
            "confidence",
            "is_confident",
            "photo_consent",
            "inference_ms",
        ):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


def setup_structured_logging() -> logging.Logger:
    """Configures root/app logger with StructuredJsonFormatter on stdout."""
    app_logger = logging.getLogger("ecoscan.api")
    level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
    app_logger.setLevel(level)

    if not app_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredJsonFormatter())
        app_logger.addHandler(handler)
        app_logger.propagate = False

    return app_logger
