import pytest

from fraudshield.core.state import CaseState
from fraudshield.core.tracing import run_traced


def test_run_traced_records_success():
    case = CaseState(case_id="C1", seed_tx="TX1")
    result = run_traced(case, "Example Agent", lambda: [1, 2], lambda value: f"{len(value)} items")

    assert result == [1, 2]
    assert case.agent_trace[0].agent == "Example Agent"
    assert case.agent_trace[0].status == "completed"
    assert case.agent_trace[0].duration_ms >= 0
    assert case.agent_trace[0].summary == "2 items"


def test_run_traced_records_failure_and_propagates():
    case = CaseState(case_id="C1", seed_tx="TX1")

    def fail():
        raise ValueError("agent failure")

    with pytest.raises(ValueError, match="agent failure"):
        run_traced(case, "Example Agent", fail, str)

    assert case.agent_trace[0].status == "failed"
    assert case.agent_trace[0].summary == "Raised ValueError"
