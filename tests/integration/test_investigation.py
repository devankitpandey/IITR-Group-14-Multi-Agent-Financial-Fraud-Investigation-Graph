
"""Integration tests: end-to-end investigation through the service layer."""
import os

import pandas as pd

from fraudshield.agents.orchestration import get_supervisor
from fraudshield.services.health import health_check
from fraudshield.services.investigation import InvestigationService, load_data


def test_end_to_end_case_via_service():
    df = load_data()
    service = InvestigationService().fit(df)
    sup = service.supervisor
    hold = df[df["split"] == "holdout"]
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    row = scored.sort_values("score", ascending=False).iloc[0]

    ctx, _ = service.case_context(scored, hold, row["tx_id"])
    case, md, dt = service.investigate("FRD-I", ctx, hold, label=row["scenario"])
    assert case.status == "closed"
    assert "# Case Report FRD-I" in md
    assert case.retry_count <= sup.s.max_critic_retries
    assert "human investigation" in md.lower()
    assert case.agent_trace
    assert {"Detection Agent", "Graph Agent", "Evidence / RAG Agent",
            "Risk Agent", "Critic Agent", "Report Agent"} <= {
                step.agent for step in case.agent_trace
            }


def test_report_saved(tmp_path):
    df = load_data()
    service = InvestigationService().fit(df)
    service.settings.reports_dir = str(tmp_path)
    out = service.save_report("FRD-X", "# Case Report FRD-X\n")
    assert os.path.exists(out)


def test_health_check_with_rag():
    from fraudshield.agents.rag import RAGAgent
    rag = RAGAgent("data/knowledge_base")
    h = health_check(rag=rag)
    assert h["rag_backend"] == rag.backend
    assert h["knowledge_base"]["docs"] > 0
