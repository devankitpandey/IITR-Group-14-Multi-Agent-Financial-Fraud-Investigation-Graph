"""Owner: Sathish — shared typed contracts."""
from typing import Any
from pydantic import BaseModel, Field
class Signal(BaseModel):
    tx_id: str
    score: float
    reasons: list[str] = Field(default_factory=list)
class Evidence(BaseModel):
    source_id: str
    section: str
    excerpt: str
    relevance: float = 0
class Case(BaseModel):
    case_id: str
    flagged_ids: list[str] = Field(default_factory=list)
    signals: list[Signal] = Field(default_factory=list)
    graph: dict[str, Any] = Field(default_factory=dict)
    evidence: list[Evidence] = Field(default_factory=list)
    risk: dict[str, Any] = Field(default_factory=dict)
    critique: dict[str, Any] = Field(default_factory=dict)
    report: dict[str, Any] = Field(default_factory=dict)
    review_status: str = 'PENDING_HUMAN_REVIEW'
    retries: int = 0
