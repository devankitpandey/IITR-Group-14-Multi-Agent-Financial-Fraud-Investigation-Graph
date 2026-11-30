
"""Supervisor Agent: routes each case through the agent workflow with a
bounded Critic reinvestigation loop (proposal feedback-loop control).

Pure-Python state machine by default (LangGraph backend can be added as a
drop-in alternative implementing the same routing rules).
"""
from __future__ import annotations
import time
import pandas as pd
from ...core.config import Settings, get_settings
from ...core.state import CaseState
from ...core.tracing import run_traced
from ..detection import FraudDetectionAgent
from ..graph_intel import GraphInvestigationAgent
from ..graph_model import GraphIntelligenceAgent
from ..rag import RAGAgent
from ..risk import RiskAssessmentAgent
from ..critic import CriticAgent
from ..report import ReportAgent
from ...core.logging import get_logger

log = get_logger("agents.orchestration")

RETRIEVAL_QUESTIONS = {
    "default":    ["rapid pass-through and structuring indicators",
                   "circular fund flow typology and investigation steps",
                   "legitimate explanations for fast large transfers"],
    "path":       ["rapid pass-through layering typology", "money mule conduit behavior"],
    "cycle":      ["circular fund flow typology", "structuring and layering differences"],
    "spike":      ["sudden activity spike on dormant account", "money-mule burst behavior"],
    "component":  ["money mule conduit behavior", "legitimate look-alikes for bursts"],
}

class Supervisor:
    name = "Supervisor Agent"

    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self.detector = FraudDetectionAgent(self.s.flag_threshold)
        self.graph = GraphInvestigationAgent(self.s.case_window_hours)
        self.graph_model = self._load_graph_model()
        self.rag = RAGAgent(self.s.kb_dir)
        self.risk = RiskAssessmentAgent()
        self.critic = CriticAgent()
        self.reporter = ReportAgent()

    def fit_detector(self, train_tx: pd.DataFrame):
        self.detector.fit(train_tx); return self

    def _load_graph_model(self) -> GraphIntelligenceAgent | None:
        return load_graph_model(self.s)

    def open_case(self, case_id: str, tx: pd.DataFrame, label=None) -> CaseState:
        seed = tx.iloc[0]
        return CaseState(case_id=case_id, seed_tx=seed["tx_id"], label=label)

    def _questions_for(self, case: CaseState) -> list[str]:
        kinds = {g.kind for g in case.graph_findings}
        if "path" in kinds: return RETRIEVAL_QUESTIONS["path"]
        if "cycle" in kinds: return RETRIEVAL_QUESTIONS["cycle"]
        if any("burst" in " ".join(f.reasons) for f in case.flags):
            return RETRIEVAL_QUESTIONS["spike"]
        if "component" in kinds: return RETRIEVAL_QUESTIONS["component"]
        return RETRIEVAL_QUESTIONS["default"]

    def investigate(self, case: CaseState, tx: pd.DataFrame,
                    all_tx: pd.DataFrame) -> CaseState:
        """Full workflow with bounded retry loop. Returns closed case."""
        start = time.time()
        case.status = "investigating"
        log.info("case %s opened: %d context tx", case.case_id, len(tx))
        # 2 Detection
        case.flags = run_traced(
            case, "Detection Agent", lambda: self.detector.run(tx),
            lambda flags: f"{len(flags)} transaction flags",
        )
        case.draft_claims = [f"{f.tx_id}: {'; '.join(f.reasons)}"
                             for f in case.flags[:8]]
        while True:
            if time.time() - start > self.s.case_timeout_seconds:
                case.uncertainties.append("case timeout reached; partial evidence")
                break
            # 4 Graph + RAG (re-run on reinvestigation; cheap & deterministic)
            case.graph_findings = run_traced(
                case, "Graph Agent",
                lambda: self.graph.investigate(case.flags, all_tx),
                lambda findings: f"{len(findings)} graph findings",
            )
            if self.graph_model is not None:
                case.graph_findings = case.graph_findings + run_traced(
                    case, "Graph Intelligence Agent",
                    lambda: self._graph_model_findings(case),
                    lambda findings: f"{len(findings)} trained graph-risk findings",
                )
            case.evidence = run_traced(
                case, "Evidence / RAG Agent",
                lambda: self.rag.retrieve(self._questions_for(case)),
                lambda evidence: f"{len(evidence)} passages retrieved",
            )
            # 6 Risk
            case = run_traced(
                case, "Risk Agent", lambda: self.risk.assess(case),
                lambda result: f"{result.priority.value} priority; "
                               f"{len(result.risk_indicators)} indicators",
            )
            # 5 Critic
            case = run_traced(
                case, "Critic Agent", lambda: self.critic.run(case),
                lambda result: "approved" if result.critic_approved
                else f"{len(result.critic_issues)} issue(s)",
            )
            if case.critic_approved or case.retry_count >= self.s.max_critic_retries:
                if not case.critic_approved:
                    case.uncertainties.append(
                        "critic issues unresolved after retry limit; human judgment required")
                break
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
        case.status = "reporting"
        log.info("case %s investigated: priority=%s approved=%s retries=%d (%.1fs)",
                 case.case_id, case.priority.value, case.critic_approved,
                 case.retry_count, time.time() - start)
        return case

    def _graph_model_findings(self, case: CaseState) -> list:
        return graph_model_findings(self.graph_model, case)

    def report(self, case: CaseState) -> str:
        md = run_traced(
            case, "Report Agent", lambda: self.reporter.build(case),
            lambda report: f"{len(report)} report characters",
        )
        case.status = "closed"
        return md


def graph_model_findings(graph_model: GraphIntelligenceAgent, case: CaseState) -> list:
    """Rank the case's accounts with the trained graph model; flag high-risk ones."""
    from ...core.state import GraphFinding
    accounts = sorted({f.sender for f in case.flags} | {f.receiver for f in case.flags})
    if not accounts:
        return []
    feats = graph_model.account_features_
    known = feats.reindex(accounts).dropna(how="all")
    if known.empty:
        return []
    risk = (0.6 * known["community_risk_src"].clip(0, 1)
            + 0.4 * known["passthrough_ratio"] * (known["n_sent"] > 2))
    risky = risk[risk >= 0.3].sort_values(ascending=False)
    if risky.empty:
        return []
    return [GraphFinding(
        kind="graph_model", accounts=list(risky.index),
        edges=[f.tx_id for f in case.flags
               if f.sender in risky.index or f.receiver in risky.index],
        detail="trained graph model ranks these accounts high-risk "
               "(known-suspicious neighbours / pass-through shape): "
               + ", ".join(f"{a} ({v:.2f})" for a, v in risky.items()))]


def load_graph_model(settings: Settings) -> GraphIntelligenceAgent | None:
    """Load the trained graph-intelligence artefact if present (plane 1 output).
    Missing artefact is not an error: the case still runs on rules + NetworkX
    graph analysis (rules-only fallback, non-negotiable #5)."""
    if not settings.use_graph_model:
        return None
    from pathlib import Path
    path = Path(settings.graph_model_path)
    if not path.exists():
        return None
    try:
        agent = GraphIntelligenceAgent.load(path)
        log.info("graph model loaded from %s", path)
        return agent
    except Exception as exc:
        log.warning("graph model failed to load (%s); continuing without it", exc)
        return None


def get_supervisor(settings: Settings | None = None):
    """Backend factory: LangGraph when installed/requested, else the pure-Python
    state machine. Select via Settings.orchestrator (env FRAUDSHIELD_ORCHESTRATOR):
    "auto" (default), "langgraph", or "builtin"."""
    s = settings or get_settings()
    if s.orchestrator != "builtin":
        try:
            from .supervisor_langgraph import SupervisorLangGraph
            return SupervisorLangGraph(s)
        except ImportError:
            if s.orchestrator == "langgraph":
                raise
    return Supervisor(s)
