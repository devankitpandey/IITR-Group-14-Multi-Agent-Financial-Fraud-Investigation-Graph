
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


def test_critic_accepts_real_dataset_tx_ids():
    """Canonical IDs from notebooks 00/02 (aml_…, inj_…) count as transaction references (bug B2)."""
    ids = ["aml_02a8dd395c13c2a890ae", "inj_22906b686deeb5b881753386"]
    flags = [TxFlag(tx_id=i, sender="1:A", receiver="2:B", amount=1e6,
                    timestamp="2022-09-03 10:00:00", score=0.9, reasons=["burst"]) for i in ids]
    case = CaseState(case_id="T", seed_tx=ids[0], flags=flags,
                     draft_claims=[f"{i}: burst pattern" for i in ids],
                     alternative_explanations=["salary cycle"])
    case = CriticAgent().run(case)
    assert case.critic_approved, case.critic_issues


def test_critic_flags_unknown_real_tx_id():
    case = CaseState(case_id="T", seed_tx="aml_02a8dd395c13c2a890ae", flags=[_flag()],
                     draft_claims=["aml_ffffffffffffffffffff: invented transfer"],
                     alternative_explanations=["salary cycle"])
    case = CriticAgent().run(case)
    assert any(i.kind == "missing_evidence" for i in case.critic_issues)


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
