
"""Report Agent: renders the validated case state into a human-reviewable,
evidence-backed markdown report. Falls back to a deterministic template when
no LLM is configured (proposal: LLM cost is an explicit evaluation dimension).
"""
from __future__ import annotations
from datetime import datetime, timezone
from ..core.state import CaseState

class ReportAgent:
    name = "Report Agent"

    def build(self, case: CaseState) -> str:
        lines = [f"# Case Report {case.case_id}",
                 f"**Priority:** {case.priority.value}   ",
                 f"**Status:** {case.status}   ",
                 f"**Generated:** {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
                 "", "## 1. Summary", ""]
        top = (f"Case {case.case_id} concerns {len(case.flags)} flagged transfer(s) "
               f"involving {len({f.sender for f in case.flags} | {f.receiver for f in case.flags})} account(s). ")
        if case.graph_findings:
            top += "Graph analysis found linked fund-flow structure: " +                    "; ".join(g.detail for g in case.graph_findings) + "."
        else:
            top += "No linked fund-flow structure was detected."
        lines += [top, ""]
        lines += ["## 2. Indicators", ""]
        lines += [f"- {i}" for i in case.risk_indicators] or ["- (none)"]
        lines += ["", "## 3. Evidence", "", "### Flagged transactions", ""]
        lines += ["| TX | From | To | Amount | Score | Signals |", "|---|---|---|---|---|---|"]
        for f in case.flags:
            lines.append(f"| {f.tx_id} | {f.sender} | {f.receiver} | "
                         f"{f.amount:,.2f} | {f.score:.2f} | {'; '.join(f.reasons)} |")
        lines += ["", "### Retrieved guidance", ""]
        if case.evidence:
            for e in case.evidence:
                lines.append(f"- **{e.source_id} § {e.section}** — {e.excerpt}")
        else:
            lines.append("- No external guidance retrieved.")
        lines += ["", "## 4. Investigator notes (draft claims)", ""]
        lines += [f"- {c}" for c in case.draft_claims] or ["- (none)"]
        if case.alternative_explanations:
            lines += ["", "## 5. Alternative (legitimate) explanations", ""]
            lines += [f"- {a}" for a in case.alternative_explanations]
        lines += ["", "## 6. Uncertainties", ""]
        lines += [f"- {u}" for u in case.uncertainties] or ["- None recorded."]
        lines += ["", "## 7. Recommendation", "",
                  "Refer for **human investigation** — this report documents "
                  "suspicious indicators and evidence; it is **not** a definitive "
                  "fraud finding. No automated action should be taken against "
                  "the involved accounts on the basis of this prototype alone.",
                  "", "## 8. Critic review", ""]
        if case.critic_issues:
            lines += [f"- [{i.severity}] {i.kind}: {i.detail}" for i in case.critic_issues]
        else:
            lines += ["- No issues. Critic approved the evidence chain."]
        lines += [f"- Critic retries used: {case.retry_count}"]
        return "\n".join(lines)
