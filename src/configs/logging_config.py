"""Centralized logging configuration for TaskSphere backend."""

import logging
import sys
from src.configs.config import LOG_LEVEL


def configure_logging(level: str | None = None) -> None:
    """Configure root application logger with structured formatting."""
    resolved_level = getattr(logging, (level or LOG_LEVEL).upper(), logging.INFO)
    logging.basicConfig(
        level=resolved_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger instance."""
    return logging.getLogger(name)
