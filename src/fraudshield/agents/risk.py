
"""Risk Assessment Agent: turns signals + graph findings into explainable
priority indicators (Low / Medium / High). No opaque score without reasons."""
from __future__ import annotations
from ..core.state import CaseState, Priority

class RiskAssessmentAgent:
    name = "Risk Assessment Agent"

    def assess(self, case: CaseState) -> CaseState:
        indicators: list[str] = []
        score = 0
        mx = max((f.score for f in case.flags), default=0.0)
        if mx >= 0.8: score += 2; indicators.append(f"strong model consensus (score {mx:.2f})")
        elif mx >= 0.5: score += 1; indicators.append(f"elevated model score ({mx:.2f})")
        if any(g.kind == "path" for g in case.graph_findings):
            score += 3; indicators.append("rapid onward-transfer chain through multiple accounts")
        if any(g.kind == "cycle" for g in case.graph_findings):
            score += 3; indicators.append("circular fund flow (funds return toward origin)")
        if any(g.kind == "graph_model" for g in case.graph_findings):
            score += 2; indicators.append("trained graph model flags accounts with "
                                          "known-suspicious neighbours / pass-through shape")
        if any("burst" in " ".join(f.reasons) or "pass-through" in " ".join(f.reasons)
               for f in case.flags):
            score += 1; indicators.append("unusual velocity / pass-through pattern")
        if len({f.receiver for f in case.flags} | {f.sender for f in case.flags}) >= 4:
            score += 1; indicators.append("several previously unlinked accounts now connected")
        case.risk_indicators = indicators
        case.priority = Priority.high if score >= 5 else Priority.medium if score >= 2 else Priority.low
        if case.priority is Priority.high and not case.uncertainties:
            case.uncertainties.append("business purpose and customer context not yet established")
        return case
