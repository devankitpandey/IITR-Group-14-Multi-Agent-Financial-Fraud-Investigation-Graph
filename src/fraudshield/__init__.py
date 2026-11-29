
"""FraudShield AI — explainable multi-agent fraud investigation."""
from fraudshield.core.config import Settings, get_settings
from fraudshield.core.state import (CaseState, Priority, TxFlag, GraphFinding,
                                    EvidenceItem, CriticIssue)
from fraudshield.data.dataset import build_dataset, ensure_data
from fraudshield.agents import (FraudDetectionAgent, GraphInvestigationAgent,
                                RAGAgent, RiskAssessmentAgent, CriticAgent,
                                ReportAgent)
from fraudshield.agents.orchestration import Supervisor, get_supervisor
from fraudshield.services.investigation import InvestigationService

__version__ = "0.2.0"

__all__ = [
    "Settings", "get_settings",
    "CaseState", "Priority", "TxFlag", "GraphFinding", "EvidenceItem", "CriticIssue",
    "build_dataset", "ensure_data",
    "FraudDetectionAgent", "GraphInvestigationAgent", "RAGAgent",
    "RiskAssessmentAgent", "CriticAgent", "ReportAgent",
    "Supervisor", "get_supervisor", "InvestigationService",
]
