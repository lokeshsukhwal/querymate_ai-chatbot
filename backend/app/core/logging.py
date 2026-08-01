"""Structured logging setup using loguru.

Logging is intentionally simple: stdout + rotating file. There is no bundled
admin UI for logs per the JD ("avoid turning logs into a separate admin UI
feature") -- logs are meant for host-platform infrastructure / ops tooling to tail
or ship elsewhere (e.g. to a SIEM) if desired.
"""
import sys

from loguru import logger

from app.core.config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    logger.remove()
    logger.add(sys.stdout, level=settings.LOG_LEVEL, backtrace=False, diagnose=False)
    logger.add(
        "./storage/service.log",
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="14 days",
        enqueue=True,
    )


__all__ = ["configure_logging", "logger"]
