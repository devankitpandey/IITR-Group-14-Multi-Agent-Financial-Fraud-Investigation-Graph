
"""Unit tests: critic, risk, report agents."""
from fraudshield.agents.critic import CriticAgent
from fraudshield.agents.risk import RiskAssessmentAgent
from fraudshield.agents.report import ReportAgent
from fraudshield.core.state import (CaseState, CriticIssue, GraphFinding,
                                    Priority, TxFlag)


def _flag(score=0.9, reasons=("burst: 6 tx in 24h",)):
    return TxFlag(tx_id="TX00001", sender="A001", receiver="A002",
                  amount=5000.0, timestamp="2025-01-05 10:00:00",
                  score=score, reasons=list(reasons))


def test_critic_requires_alternative_for_high_priority():
    case = CaseState(case_id="T", seed_tx="TX00001",
                     flags=[_flag()], priority=Priority.high)
    case = CriticAgent().run(case)
    assert not case.critic_approved
    assert any(i.kind == "missing_alternative" for i in case.critic_issues)


def test_critic_approves_supported_claim():
    case = CaseState(case_id="T", seed_tx="TX00001", flags=[_flag()],
                     draft_claims=["TX00001: burst pattern"],
                     alternative_explanations=["salary cycle"])
    case = CriticAgent().run(case)
    assert case.critic_approved


def test_risk_high_on_chain():
    case = CaseState(case_id="T", seed_tx="TX00001", flags=[_flag()],
                     graph_findings=[GraphFinding(kind="path", accounts=["A", "B"])])
    case = RiskAssessmentAgent().assess(case)
    assert case.priority == Priority.high
    assert case.risk_indicators


def test_report_mentions_human_review():
    case = CaseState(case_id="FRD-T", seed_tx="TX00001", flags=[_flag()])
    md = ReportAgent().build(case)
    assert "# Case Report FRD-T" in md
    assert "human investigation" in md.lower()
