
"""Unit tests: graph intelligence agent (trained graph-feature model)."""
import numpy as np
import pandas as pd

from fraudshield.agents.graph_model import GraphIntelligenceAgent
from fraudshield.features.graph_features import (TX_FEATURES,
                                                 account_graph_features,
                                                 attach_graph_features)


def _canonical(n=400, seed=0):
    """Small canonical-schema frame with an injected fan-out/pass-through ring."""
    rng = np.random.default_rng(seed)
    ts = pd.date_range("2022-09-01", periods=n, freq="min", tz="UTC")
    src = [f"A{rng.integers(0, 60):03d}" for _ in range(n)]
    dst = [f"A{rng.integers(60, 120):03d}" for _ in range(n)]
    df = pd.DataFrame({
        "tx_id": [f"T{i:05d}" for i in range(n)],
        "ts": ts, "src_acct": src, "dst_acct": dst,
        "amount_base": rng.uniform(100, 5000, n).round(2),
        "is_suspicious": False, "typology": "normal", "scenario_id": "",
    })
    # suspicious ring: MULE collects from many senders and forwards to one hub
    ring = pd.DataFrame({
        "tx_id": [f"T9{i:04d}" for i in range(40)],
        "ts": pd.date_range("2022-09-01 12:00", periods=40, freq="min", tz="UTC"),
        "src_acct": ["MULE"] * 20 + [f"S{i:02d}" for i in range(20)],
        "dst_acct": [f"S{i:02d}" for i in range(20)] + ["MULE"] * 20,
        "amount_base": 10_000.0,
        "is_suspicious": True, "typology": "fan_in", "scenario_id": "ring1",
    })
    return pd.concat([df, ring], ignore_index=True).sort_values("ts").reset_index(drop=True)


def test_account_graph_features_shapes():
    tx = _canonical()
    feats = account_graph_features(tx, {"MULE"})
    assert {"fan_out_ratio", "fan_in_ratio", "passthrough_ratio",
            "community_risk_src"} <= set(feats.columns)
    assert feats.loc["MULE", "passthrough_ratio"] > 0.9
    # a sender paying MULE has a known-suspicious counterparty
    assert feats.loc["S00", "community_risk_src"] > 0
    # leakage guard: labels never appear as features
    assert not {"is_suspicious", "typology", "scenario_id"} & set(feats.columns)


def test_attach_graph_features_matrix():
    tx = _canonical()
    X = attach_graph_features(tx, account_graph_features(tx, {"MULE"}))
    assert list(X.columns) == TX_FEATURES
    assert len(X) == len(tx)
    assert not X.isna().any().any()


def test_fit_score_run_and_reasons():
    tx = _canonical()
    cut = int(len(tx) * 0.7)
    agent = GraphIntelligenceAgent(flag_threshold=0.5).fit(
        tx.iloc[:cut], val_tx=tx.iloc[cut:], train_suspicious_accounts={"MULE"})
    scored = agent.score(tx.iloc[cut:])
    assert scored["graph_score"].between(0, 1).all()
    flags = agent.run(tx.iloc[cut:])
    assert len(flags) >= 1  # rank-based flagging: top slice of the batch
    scored_flags = scored.loc[scored["tx_id"].isin({f.tx_id for f in flags}), "graph_score"]
    assert (scored_flags >= scored["graph_score"].quantile(0.99)).all()
    assert all(isinstance(f.reasons, list) and f.reasons for f in flags)
    risk = agent.account_risk(top_n=5)
    assert "graph_account_risk" in risk.columns and len(risk) <= 5


def test_save_load_roundtrip(tmp_path):
    tx = _canonical()
    agent = GraphIntelligenceAgent().fit(tx, train_suspicious_accounts={"MULE"})
    path = agent.save(tmp_path / "graph_model.joblib")
    loaded = GraphIntelligenceAgent.load(path)
    a = agent.score(tx.head(50))["graph_score"].to_numpy()
    b = loaded.score(tx.head(50))["graph_score"].to_numpy()
    assert np.allclose(a, b)
    assert (tmp_path / "graph_model.manifest.json").exists()


def test_supervisor_runs_without_artefact(tmp_path, monkeypatch):
    """Rules-only fallback: supervisor works when no graph model file exists."""
    monkeypatch.setenv("FRAUDSHIELD_GRAPH_MODEL_PATH", str(tmp_path / "missing.joblib"))
    from fraudshield.core.config import Settings
    from fraudshield.agents.orchestration.supervisor import Supervisor
    sup = Supervisor(Settings(_env_file=None))
    assert sup.graph_model is None
