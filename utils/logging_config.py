"""Structured JSON logging with daily rotation and retention."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any

from utils.constants import LOG_LEVEL_DEFAULT, LOG_RETENTION_DAYS_DEFAULT


class JsonFormatter(logging.Formatter):
    """Formats log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        # Include custom fields attached via `extra`.
        for key in ("event_type", "order_id", "file_id", "customer_id", "metadata"):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)
        # Redact secrets from URLs / tokens if present in extra.
        for secret_key in ("jwt", "token", "signed_url", "url"):
            if secret_key in log_entry:
                log_entry[secret_key] = "[REDACTED]"
        return json.dumps(log_entry, ensure_ascii=False)


class DailyRotatingJsonHandler(TimedRotatingFileHandler):
    """TimedRotatingFileHandler that enforces retention by removing old files."""

    def __init__(self, filename: str, retention_days: int, **kwargs: Any) -> None:
        super().__init__(
            filename,
            when="midnight",
            interval=1,
            backupCount=retention_days,
            encoding="utf-8",
            **kwargs,
        )
        self.retention_days = retention_days
        self._enforce_retention()

    def _enforce_retention(self) -> None:
        log_dir = Path(self.baseFilename).parent
        if not log_dir.exists():
            return
        now = datetime.now(UTC)
        for path in log_dir.glob("*.log*"):
            try:
                mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
                age_days = (now - mtime).days
                if age_days > self.retention_days:
                    path.unlink()
            except OSError:
                pass


def setup_logging(
    log_dir: str | Path = "logs",
    level: str = LOG_LEVEL_DEFAULT,
    retention_days: int = LOG_RETENTION_DAYS_DEFAULT,
    console: bool = True,
) -> None:
    """Configure root logging with JSON file output and optional console."""
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    log_file = log_path / "cafenet.log"

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Clear any pre-existing handlers (e.g. from basicConfig).
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    file_handler = DailyRotatingJsonHandler(str(log_file), retention_days=retention_days)
    file_handler.setFormatter(JsonFormatter())
    root_logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        root_logger.addHandler(console_handler)

    logging.getLogger("supabase").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)

    logging.getLogger(__name__).info("Logging initialized", extra={"event_type": "startup"})


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def log_event(
    logger: logging.Logger,
    level: int,
    message: str,
    *,
    event_type: str | None = None,
    order_id: str | None = None,
    file_id: str | None = None,
    customer_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Emit a structured log event with optional context fields."""
    extra: dict[str, Any] = {}
    if event_type:
        extra["event_type"] = event_type
    if order_id:
        extra["order_id"] = order_id
    if file_id:
        extra["file_id"] = file_id
    if customer_id:
        extra["customer_id"] = customer_id
    if metadata:
        extra["metadata"] = metadata
    logger.log(level, message, extra=extra)


# Backwards-compatible module-level helpers used by services.
logger = get_logger("cafenet")


def info(message: str, **extra: Any) -> None:
    logger.info(message, extra=extra or None)


def error(message: str, **extra: Any) -> None:
    logger.error(message, extra=extra or None)


def warning(message: str, **extra: Any) -> None:
    logger.warning(message, extra=extra or None)


def debug(message: str, **extra: Any) -> None:
    logger.debug(message, extra=extra or None)
