
"""Supervisor orchestration backends.

`get_supervisor()` selects the LangGraph backend when available/requested,
otherwise the pure-Python state machine. Both expose the same interface:
fit_detector / open_case / investigate / report.
"""
from .supervisor import Supervisor, get_supervisor

__all__ = ["Supervisor", "get_supervisor"]
