
"""Smoke tests: python -m pytest tests/  (or run directly)."""
import os, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)
import pandas as pd
from fraudshield.data_gen import build_dataset, ensure_data
from fraudshield.supervisor import Supervisor

def test_dataset_shape():
    df = build_dataset(seed=1)
    assert len(df) >= 10_000 and df["tx_id"].is_unique
    assert set(df["scenario"].unique()) >= {"normal", "passthrough", "circular",
                                            "spike", "lookalike"}

def test_end_to_end_case(tmp_path=None):
    df = build_dataset(seed=2)
    train = df[df["split"] == "dev"]; hold = df[df["split"] == "holdout"]
    sup = Supervisor().fit_detector(train)
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    row = scored.sort_values("score", ascending=False).iloc[0]
    accts = {row["sender"], row["receiver"]}; t0 = row["_ts"]
    ctx = hold[((hold["sender"].isin(accts)) | (hold["receiver"].isin(accts))) &
               (hold["_ts"] - t0).abs() <= 72 * 3600]
    case = sup.open_case("FRD-T", ctx, label=row["scenario"])
    case = sup.investigate(case, ctx, hold)
    md = sup.report(case)
    assert case.status == "closed"
    assert "# Case Report FRD-T" in md
    assert case.retry_count <= sup.s.max_critic_retries
    assert "human investigation" in md.lower()

def test_knowledge_base_index_stats():
    from fraudshield.rag import RAGAgent
    rag = RAGAgent("data/knowledge_base")
    stats = rag.index_stats()
    assert stats["backend"] == rag.backend
    assert stats["docs"] > 0
    assert stats["sources"]

if __name__ == "__main__":
    test_dataset_shape(); test_end_to_end_case(); test_knowledge_base_index_stats()
    print("smoke tests passed")
