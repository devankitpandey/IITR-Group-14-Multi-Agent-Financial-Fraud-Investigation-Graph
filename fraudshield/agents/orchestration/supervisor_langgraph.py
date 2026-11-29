
"""LangGraph backend for the Supervisor Agent (proposal: LangGraph conditional
routing). Same public interface as the pure-Python Supervisor in
supervisor.py, so scripts can swap backends via get_supervisor().

Graph topology:
  detection -> graph_analysis -> rag_retrieval -> risk_assessment -> critic
  critic --conditional--> report                (approved / retry limit / timeout)
  critic --conditional--> graph_analysis          (reinvestigate, bounded)

Controls (proposal): retries bounded by max_critic_retries, case timeout,
critic fixes applied before re-routing.
"""
from __future__ import annotations
import time
import pandas as pd
from langgraph.graph import StateGraph, END
from ...core.config import Settings, get_settings
from ...core.state import CaseState
from ...core.tracing import run_traced
from ..detection import FraudDetectionAgent
from ..graph_intel import GraphInvestigationAgent
from ..rag import RAGAgent
from ..risk import RiskAssessmentAgent
from ..critic import CriticAgent
from ..report import ReportAgent

RETRIEVAL_QUESTIONS = {
    "default":    ["rapid pass-through and structuring indicators",
                   "circular fund flow typology and investigation steps",
                   "legitimate explanations for fast large transfers"],
    "path":       ["rapid pass-through layering typology", "money mule conduit behavior"],
    "cycle":      ["circular fund flow typology", "structuring and layering differences"],
    "spike":      ["sudden activity spike on dormant account", "money-mule burst behavior"],
    "component":  ["money mule conduit behavior", "legitimate look-alikes for bursts"],
}

class SupervisorLangGraph:
    """LangGraph-orchestrated agent workflow (drop-in for Supervisor)."""
    name = "Supervisor Agent (LangGraph)"

    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self.detector = FraudDetectionAgent(self.s.flag_threshold)
        self.graph = GraphInvestigationAgent(self.s.case_window_hours)
        from .supervisor import load_graph_model
        self.graph_model = load_graph_model(self.s)
        self.rag = RAGAgent(self.s.kb_dir)
        self.risk = RiskAssessmentAgent()
        self.critic = CriticAgent()
        self.reporter = ReportAgent()
        self._app = self._build_graph()
        self._case_ctx: tuple = ()   # (tx_df, all_tx_df, deadline) — per-case scratch

    # ---- node wrappers (each mutates and returns CaseState) -----------------
    def _node_detection(self, case: CaseState) -> CaseState:
        tx, all_tx, _ = self._case_ctx
        case.flags = run_traced(
            case, "Detection Agent", lambda: self.detector.run(tx),
            lambda flags: f"{len(flags)} transaction flags",
        )
        case.draft_claims = [f"{f.tx_id}: {'; '.join(f.reasons)}"
                             for f in case.flags[:8]]
        return case

    def _node_graph(self, case: CaseState) -> CaseState:
        _, all_tx, _ = self._case_ctx
        case.graph_findings = run_traced(
            case, "Graph Agent",
            lambda: self.graph.investigate(case.flags, all_tx),
            lambda findings: f"{len(findings)} graph findings",
        )
        if self.graph_model is not None:
            from .supervisor import graph_model_findings
            case.graph_findings = case.graph_findings + run_traced(
                case, "Graph Intelligence Agent",
                lambda: graph_model_findings(self.graph_model, case),
                lambda findings: f"{len(findings)} trained graph-risk findings",
            )
        return case

    def _questions_for(self, case: CaseState) -> list[str]:
        kinds = {g.kind for g in case.graph_findings}
        if "path" in kinds: return RETRIEVAL_QUESTIONS["path"]
        if "cycle" in kinds: return RETRIEVAL_QUESTIONS["cycle"]
        if any("burst" in " ".join(f.reasons) for f in case.flags):
            return RETRIEVAL_QUESTIONS["spike"]
        if "component" in kinds: return RETRIEVAL_QUESTIONS["component"]
        return RETRIEVAL_QUESTIONS["default"]

    def _node_rag(self, case: CaseState) -> CaseState:
        case.evidence = run_traced(
            case, "Evidence / RAG Agent",
            lambda: self.rag.retrieve(self._questions_for(case)),
            lambda evidence: f"{len(evidence)} passages retrieved",
        )
        return case

    def _node_risk(self, case: CaseState) -> CaseState:
        return run_traced(
            case, "Risk Agent", lambda: self.risk.assess(case),
            lambda result: f"{result.priority.value} priority; "
                           f"{len(result.risk_indicators)} indicators",
        )

    def _node_critic(self, case: CaseState) -> CaseState:
        _, _, deadline = self._case_ctx
        case = run_traced(
            case, "Critic Agent", lambda: self.critic.run(case),
            lambda result: "approved" if result.critic_approved
            else f"{len(result.critic_issues)} issue(s)",
        )
        if case.critic_approved:
            return case
        if case.retry_count >= self.s.max_critic_retries:
            case.uncertainties.append(
                "critic issues unresolved after retry limit; human judgment required")
            return case
        if time.time() > deadline:
            case.uncertainties.append("case timeout reached; partial evidence")
            return case
        # reinvestigate: fix what the Critic flagged
        case.retry_count += 1
        kinds = {i.kind for i in case.critic_issues}
        if "missing_alternative" in kinds and not case.alternative_explanations:
            case.alternative_explanations = [
                "salary/rent or vendor settlement cycle (fast but one-hop, recurring)",
                "business escrow or loan disbursement with scheduled onward payment",
                "family support remittance between related accounts"]
        if "missing_evidence" in kinds or "unsupported_claim" in kinds:
            case.draft_claims = [c for c in case.draft_claims
                                 if any(f.tx_id in c for f in case.flags)]
        return case

    # ---- conditional routing -------------------------------------------------
    def _route_after_critic(self, case: CaseState) -> str:
        _, _, deadline = self._case_ctx
        if case.critic_approved: return "report"
        if (case.retry_count >= self.s.max_critic_retries
                or time.time() > deadline): return "report"
        return "reinvestigate"

    def _node_report(self, case: CaseState) -> CaseState:
        case.status = "reporting"
        case.report_md = run_traced(
            case, "Report Agent", lambda: self.reporter.build(case),
            lambda report: f"{len(report)} report characters",
        )
        case.status = "closed"
        return case

    def _build_graph(self):
        g = StateGraph(CaseState)
        g.add_node("detection", self._node_detection)
        g.add_node("graph_analysis", self._node_graph)
        g.add_node("rag_retrieval", self._node_rag)
        g.add_node("risk_assessment", self._node_risk)
        g.add_node("critic", self._node_critic)
        g.add_node("report", self._node_report)
        g.set_entry_point("detection")
        g.add_edge("detection", "graph_analysis")
        g.add_edge("graph_analysis", "rag_retrieval")
        g.add_edge("rag_retrieval", "risk_assessment")
        g.add_edge("risk_assessment", "critic")
        g.add_conditional_edges("critic", self._route_after_critic,
                                {"report": "report",
                                 "reinvestigate": "graph_analysis"})
        g.add_edge("report", END)
        return g.compile()

    # ---- public API (same as Supervisor) ------------------------------------
    def fit_detector(self, train_tx: pd.DataFrame):
        self.detector.fit(train_tx); return self

    def open_case(self, case_id: str, tx: pd.DataFrame, label=None) -> CaseState:
        return CaseState(case_id=case_id, seed_tx=tx.iloc[0]["tx_id"], label=label)

    def investigate(self, case: CaseState, tx: pd.DataFrame,
                    all_tx: pd.DataFrame) -> CaseState:
        self._case_ctx = (tx, all_tx, time.time() + self.s.case_timeout_seconds)
        case.status = "investigating"
        try:
            final = self._app.invoke(case)
            return CaseState.model_validate(final)
        finally:
            self._case_ctx = ()

    def report(self, case: CaseState) -> str:
        return case.report_md or self.reporter.build(case)
