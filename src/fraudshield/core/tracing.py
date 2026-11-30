"""Small helper for structured per-case agent execution traces."""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from .state import AgentTrace, CaseState

T = TypeVar("T")


def run_traced(case: CaseState, agent: str, operation: Callable[[], T],
               summary: Callable[[T], str]) -> T:
    """Run one agent step, recording completion or failure before returning."""
    started = time.perf_counter()
    try:
        result = operation()
    except Exception as exc:
        case.agent_trace.append(AgentTrace(
            agent=agent, status="failed",
            duration_ms=(time.perf_counter() - started) * 1000,
            summary=f"Raised {type(exc).__name__}",
        ))
        raise

    case.agent_trace.append(AgentTrace(
        agent=agent, status="completed",
        duration_ms=(time.perf_counter() - started) * 1000,
        summary=summary(result),
    ))
    return result
