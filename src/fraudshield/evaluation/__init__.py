
"""Evaluation engine: System A (transaction-only), B (+graph), C (full
multi-agent stack) on the same held-out labeled scenarios.

System C adds investigation-quality metrics: evidence completeness (share
of cases whose claims cite real tx ids), citation correctness
(critic-approved share), investigation time, and estimated LLM cost per case.
"""
from .runner import evaluate, prf
from .model_comparison import compare_models
from .rag_quality import evaluate_rag_quality

__all__ = ["evaluate", "prf", "compare_models", "evaluate_rag_quality"]
