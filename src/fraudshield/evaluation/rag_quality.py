"""Labeled retrieval and evidence-grounding checks for the local RAG corpus."""
from __future__ import annotations

import json
import os
import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from ..agents.rag import RAGAgent

_CASES = (
    {
        "query": "rapid pass-through layering funds forwarded within hours",
        "relevant": {("typologies_fincen_style", "Rapid pass-through (layering)")},
        "claim": "Funds arrive at an account and are forwarded to another account within hours",
    },
    {
        "query": "circular transfer flow returns funds near origin account",
        "relevant": {("typologies_fincen_style", "Circular flow")},
        "claim": "Transfers among accounts eventually return funds near the origin account",
    },
    {
        "query": "money mule receives and forwards funds account conduit behavior",
        "relevant": {("typologies_mule_accounts", "Money-mule account behavior")},
        "claim": "Mule accounts receive and forward funds and act as a conduit",
    },
    {
        "query": "legitimate payroll rent escrow vendor payments look alike fast transfers",
        "relevant": {("typologies_fincen_style", "Legitimate look-alikes")},
        "claim": "Payroll-to-rent sequences and escrow settlements can be benign",
    },
)


def _claim_coverage(claim: str, evidence: str) -> float:
    tokens = {
        token for token in re.findall(r"[a-z]{3,}", claim.lower())
        if token not in ENGLISH_STOP_WORDS
    }
    if not tokens:
        return 1.0
    evidence_tokens = set(re.findall(r"[a-z]{3,}", evidence.lower()))
    return len(tokens & evidence_tokens) / len(tokens)


def evaluate_rag_quality(rag: RAGAgent, k: int = 3) -> dict:
    """Report Recall@k, Precision@k, MRR, HitRate@k, and lexical faithfulness.

    Faithfulness is a transparent lexical coverage proxy over prewritten
    reference claims, not an LLM-as-judge score.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    query_results = []
    recalls, precisions, reciprocal_ranks, faithfulness = [], [], [], []

    for case in _CASES:
        docs = rag.index.query(case["query"], k=k, min_sim=rag.min_sim)
        retrieved = [(doc.source_id, doc.section) for doc in docs]
        relevant = case["relevant"]
        hits = [index for index, key in enumerate(retrieved, 1) if key in relevant]
        matching = [doc for doc in docs if (doc.source_id, doc.section) in relevant]
        evidence = " ".join(doc.text for doc in matching)
        coverage = _claim_coverage(case["claim"], evidence)
        recalls.append(len(set(retrieved) & relevant) / len(relevant))
        precisions.append(len(set(retrieved) & relevant) / k)
        reciprocal_ranks.append(1 / hits[0] if hits else 0.0)
        faithfulness.append(coverage)
        query_results.append({
            "query": case["query"],
            "relevant_source_sections": [
                {"source": source, "section": section}
                for source, section in sorted(relevant)
            ],
            "retrieved_source_sections": [
                {"source": doc.source_id, "section": doc.section}
                for doc in docs
            ],
            "hit": bool(hits),
            "reference_claim_coverage": round(coverage, 4),
        })

    return {
        "queries": len(_CASES),
        "k": k,
        "recall_at_k": round(sum(recalls) / len(recalls), 4),
        "precision_at_k": round(sum(precisions) / len(precisions), 4),
        "mrr": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 4),
        "hit_rate_at_k": round(sum(bool(rank) for rank in reciprocal_ranks) / len(_CASES), 4),
        "reference_claim_coverage": round(sum(faithfulness) / len(faithfulness), 4),
        "faithfulness_method": "lexical token coverage of prewritten reference claims in relevant retrieved passages; not an LLM judge",
        "results": query_results,
    }


def write_rag_quality(rag: RAGAgent, reports_dir: str = "reports", k: int = 3) -> dict:
    result = evaluate_rag_quality(rag, k=k)
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, "rag_quality.json")
    with open(path, "w", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
    result["report_path"] = path
    return result
