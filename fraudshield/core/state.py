
"""Shared structured case state exchanged by all agents (Pydantic)."""
from __future__ import annotations
from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field

class Priority(str, Enum):
    low = "Low"; medium = "Medium"; high = "High"

class TxFlag(BaseModel):
    tx_id: str
    sender: str
    receiver: str
    amount: float
    timestamp: str
    score: float
    reasons: list[str] = Field(default_factory=list)

class GraphFinding(BaseModel):
    kind: str                      # path | cycle | component
    accounts: list[str] = Field(default_factory=list)
    edges: list[str] = Field(default_factory=list)   # tx ids
    detail: str = ""

class EvidenceItem(BaseModel):
    source_id: str
    section: str
    excerpt: str
    claim_keys: list[str] = Field(default_factory=list)  # terms the excerpt supports

class CriticIssue(BaseModel):
    kind: str                      # missing_evidence | unsupported_claim | contradiction | missing_alternative
    detail: str
    severity: str = "major"

class AgentTrace(BaseModel):
    agent: str
    status: Literal["completed", "failed"]
    duration_ms: float = Field(ge=0)
    summary: str = ""

class CaseState(BaseModel):
    case_id: str
    seed_tx: str
    status: str = "open"           # open | investigating | reporting | closed
    priority: Priority = Priority.low
    flags: list[TxFlag] = Field(default_factory=list)
    graph_findings: list[GraphFinding] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    risk_indicators: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(default_factory=list)
    draft_claims: list[str] = Field(default_factory=list)
    critic_issues: list[CriticIssue] = Field(default_factory=list)
    critic_approved: bool = False
    retry_count: int = 0
    label: Optional[str] = None    # ground-truth scenario (evaluation only)
    report_md: Optional[str] = None  # populated by the Report node (LangGraph)
    notes: list[str] = Field(default_factory=list)
    agent_trace: list[AgentTrace] = Field(default_factory=list)
