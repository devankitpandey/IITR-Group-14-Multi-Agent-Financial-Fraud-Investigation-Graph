
"""Health check: dependency and backend availability for ops/ deployment.

Returns a JSON-serializable status dict usable by the Streamlit system
status panel, a future HTTP /health endpoint, or CI validation.
"""
from __future__ import annotations
import importlib
import json
import os
import sys
import time
from datetime import datetime, timezone

from ..core.config import Settings, get_settings
from ..data.sources import get_source

_STARTED_AT = time.time()


def _module_ok(name: str) -> bool:
    try:
        importlib.import_module(name)
        return True
    except ImportError:
        return False


def health_check(settings: Settings | None = None, rag=None) -> dict:
    """Report runtime health: python/deps, orchestrator, RAG backend, KB."""
    s = settings or get_settings()
    deps = {m: _module_ok(m) for m in
            ("numpy", "pandas", "sklearn", "networkx", "pydantic",
             "streamlit", "faiss", "pyvis", "langgraph", "xgboost", "shap")}
    rag_stats = None
    rag_backend = None
    if rag is not None:
        rag_backend = getattr(rag, "backend", None)
        try:
            rag_stats = rag.index_stats()
        except Exception:  # health must never raise
            rag_stats = None
    kb_count = 0
    if os.path.isdir(s.kb_dir):
        kb_count = sum(name.endswith(".md") for name in os.listdir(s.kb_dir))
    source = get_source(s)
    dataset_available = source.available()
    required_dependencies = ("numpy", "pandas", "sklearn", "networkx", "pydantic")
    issues = [f"missing required dependency: {name}" for name in required_dependencies
              if not deps[name]]
    if not dataset_available:
        issues.append(f"transaction dataset is missing ({s.data_source} source: {source.describe()['location']})")
    if not kb_count:
        issues.append("knowledge base has no Markdown sources")

    def report_age(name: str):
        path = os.path.join(s.reports_dir, name)
        if not os.path.isfile(path):
            return None
        return max(0, int(time.time() - os.path.getmtime(path)))

    return dict(
        status="degraded" if issues else "ok",
        issues=issues,
        checked_at=datetime.now(timezone.utc).isoformat(),
        uptime_seconds=round(time.time() - _STARTED_AT, 2),
        python=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        settings=dict(orchestrator=s.orchestrator,
                      flag_threshold=s.flag_threshold,
                      kb_dir=s.kb_dir, data_dir=s.data_dir, data_source=s.data_source),
        dependencies=deps,
        rag_backend=rag_backend,
        knowledge_base=rag_stats,
        deployment=dict(
            dataset_available=dataset_available,
            knowledge_base_markdown_files=kb_count,
            report_ages_seconds={
                "evaluation.json": report_age("evaluation.json"),
                "model_comparison.json": report_age("model_comparison.json"),
                "rag_quality.json": report_age("rag_quality.json"),
            },
        ),
    )


def write_health_snapshot(settings: Settings | None = None, rag=None,
                          output_path: str | None = None) -> dict:
    """Append a timestamped operational snapshot to a JSON Lines file."""
    s = settings or get_settings()
    snapshot = health_check(s, rag=rag)
    path = output_path or os.path.join(s.reports_dir, "monitoring.jsonl")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as output:
        output.write(json.dumps(snapshot, sort_keys=True) + "\n")
    snapshot["snapshot_path"] = path
    return snapshot
