
"""Critic Agent: validates evidence before reporting.

Checks (per proposal):
  1. missing evidence     — every claim must cite tx ids or retrieved source ids
  2. unsupported claim    — cited source's key terms must overlap the claim
  3. contradiction        — a claim contradicting a recorded indicator
  4. missing alternative  — legitimate explanation not documented
Approved only when no major issues remain. Bounded by supervisor retry limit.
"""
from __future__ import annotations
import re
from ..core.state import CaseState, CriticIssue

class CriticAgent:
    name = "Critic Agent"

    def check(self, case: CaseState) -> list[CriticIssue]:
        issues: list[CriticIssue] = []
        tx_ids = {f.tx_id for f in case.flags}
        cited_tx = {t for c in case.draft_claims
                    for t in re.findall(r"TX\d{5}", c)}
        # 1) every draft claim should reference at least one transaction id
        for c in case.draft_claims:
            if not re.search(r"TX\d{5}", c):
                issues.append(CriticIssue(kind="unsupported_claim",
                    detail=f"claim has no transaction reference: '{c[:80]}'"))
        # 2) claims citing tx ids must cite tx ids that exist in evidence
        orphan = cited_tx - tx_ids
        if orphan:
            issues.append(CriticIssue(kind="missing_evidence",
                detail=f"claims cite unknown transactions: {sorted(orphan)}"))
        # 3) retrieved-source support: key terms of cited evidence must appear
        for c in case.draft_claims:
            for ev in case.evidence:
                if ev.source_id in c and not set(ev.claim_keys) & set(re.findall(r"[a-z]{4,}", c.lower())):
                    issues.append(CriticIssue(kind="unsupported_claim", severity="minor",
                        detail=f"'{ev.source_id}' may not support: '{c[:60]}'"))
        # 4) alternative explanations required for High priority
        if case.priority.value == "High" and not case.alternative_explanations:
            issues.append(CriticIssue(kind="missing_alternative",
                detail="High-priority case lacks a documented legitimate explanation"))
        # 5) contradiction: claim of 'routine activity' with chain indicator
        if any("routine" in c for c in case.draft_claims) and            any(g.kind in ("path", "cycle") for g in case.graph_findings):
            issues.append(CriticIssue(kind="contradiction",
                detail="'routine activity' claim contradicts graph chain findings"))
        return issues

    def run(self, case: CaseState) -> CaseState:
        case.critic_issues = self.check(case)
        case.critic_approved = not any(i.severity == "major" for i in case.critic_issues)
        return case
