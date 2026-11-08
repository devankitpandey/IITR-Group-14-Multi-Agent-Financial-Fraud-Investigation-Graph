
"""Structured logging setup.

Library modules use get_logger(__name__) and never configure logging
themselves; entry points (scripts, Streamlit app) call setup_logging()
once at startup.
"""
from __future__ import annotations
import logging
import sys

_CONFIGURED = False


def setup_logging(level: str = "INFO") -> None:
    """Configure root logging for application entry points (idempotent)."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)-7s %(name)s — %(message)s", datefmt="%H:%M:%S"))
    root = logging.getLogger("fraudshield")
    root.addHandler(handler)
    root.setLevel(level.upper())
    root.propagate = False
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Module-level logger under the `fraudshield` namespace."""
    return logging.getLogger(f"fraudshield.{name}" if not name.startswith("fraudshield") else name)
