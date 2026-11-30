
"""Graph Intelligence Agent: trained graph-feature model for detection.

Plane (1) trains it offline from the notebook-00 output
(`datasets/interim/preprocessed_data.pkl`) via `scripts/train_graph_model.py`;
the saved artefact is loaded here and used to score transactions and rank
accounts by graph risk. Deterministic, no LLM — safe on the scoring path
(ProjectFlow.md planes 1-2).

The model consumes only graph/behavioural features (features/graph_features.py);
ground-truth columns (`is_suspicious`, `typology`, `scenario_id`) are used as
labels or dropped, never as inputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

from ..core.state import TxFlag
from ..features.graph_features import (ACCOUNT_FEATURES, TX_FEATURES,
                                       account_graph_features,
                                       attach_graph_features)


class GraphIntelligenceAgent:
    name = "Graph Intelligence Agent"

    def __init__(self, flag_threshold: float = 0.50, seed: int = 42,
                 flag_rate: float = 0.001):
        self.threshold = flag_threshold
        self.flag_rate = flag_rate  # fraction of each scored batch to flag (rank-based)
        self.seed = seed
        self.model: HistGradientBoostingClassifier | None = None
        self.account_features_: pd.DataFrame | None = None
        self.manifest: dict = {}

    # ── training (plane 1) ────────────────────────────────────────────────
    def fit(self, train_tx: pd.DataFrame, val_tx: pd.DataFrame | None = None,
            train_suspicious_accounts: set[str] | None = None,
            max_train_rows: int = 1_000_000) -> "GraphIntelligenceAgent":
        """Fit on TRAIN-period canonical transactions.

        train_suspicious_accounts must come from the train period only; it feeds
        the community-risk features and is stored so scoring uses the same map.
        """
        self._train_suspicious = set(train_suspicious_accounts or ())
        self.account_features_ = account_graph_features(train_tx, self._train_suspicious)
        X = attach_graph_features(train_tx, self.account_features_)
        y = train_tx["is_suspicious"].astype(int).to_numpy()
        if len(X) > max_train_rows:  # stratified subsample keeps the class ratio
            rng = np.random.default_rng(self.seed)
            pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
            n_neg = min(len(neg), max(0, max_train_rows - len(pos)))
            keep = np.concatenate([pos, rng.choice(neg, n_neg, replace=False)])
            rng.shuffle(keep)
            X, y = X.iloc[keep], y[keep]
        self.model = HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.08, early_stopping=True,
            validation_fraction=0.1, random_state=self.seed).fit(X, y)
        self.manifest = {
            "features": TX_FEATURES,
            "train_rows": int(len(X)),
            "train_positives": int(y.sum()),
            "n_accounts": int(len(self.account_features_)),
        }
        if val_tx is not None and len(val_tx):
            scores = self.score(val_tx)["graph_score"].to_numpy()
            yv = val_tx["is_suspicious"].astype(int).to_numpy()
            if np.unique(yv).size > 1:
                self.manifest["val_pr_auc"] = float(average_precision_score(yv, scores))
                # Operating point: flag-rate target on validation (never test).
                # F1-optimal thresholds degenerate under extreme imbalance +
                # entity shift (val positives score ~1.0, unseen accounts score
                # far lower), so we flag the top `flag_rate` of val scores.
                flag_rate = 0.001  # 0.1% of transactions -> alerts
                self.threshold = float(np.quantile(scores, 1.0 - flag_rate))
                self.manifest["tuned_threshold"] = self.threshold
                self.manifest["val_flag_rate_target"] = flag_rate
                pred = scores >= self.threshold
                tp = int((pred & (yv == 1)).sum())
                self.manifest["val_precision_at_tuned"] = float(tp / max(pred.sum(), 1))
                self.manifest["val_recall_at_tuned"] = float(tp / max(yv.sum(), 1))
        return self

    # ── scoring (plane 2/3, deterministic) ────────────────────────────────
    def score(self, tx: pd.DataFrame) -> pd.DataFrame:
        """Return tx + graph_score column (0..1).

        Graph features are recomputed on the batch being scored, so accounts
        never seen in training still get meaningful fan-in/out and pass-through
        values; community risk always comes from train-period labels only.
        """
        self._require_fit()
        batch_feats = account_graph_features(tx, self._train_suspicious)
        X = attach_graph_features(tx, batch_feats)
        out = tx.reset_index(drop=True).copy()
        out["graph_score"] = self.model.predict_proba(X[TX_FEATURES].fillna(0.0))[:, 1]
        return out

    def account_risk(self, top_n: int = 20) -> pd.DataFrame:
        """Rank accounts by known-suspicious-neighbour share and pass-through shape."""
        self._require_fit()
        f = self.account_features_
        risk = (0.6 * f["community_risk_src"].clip(0, 1)
                + 0.4 * f["passthrough_ratio"] * (f["n_sent"] > 2))
        out = f.assign(graph_account_risk=risk).sort_values(
            "graph_account_risk", ascending=False)
        return out.head(top_n).reset_index()

    def run(self, tx: pd.DataFrame) -> list[TxFlag]:
        """Emit TxFlag records for the top-`flag_rate` transactions of the batch.

        Rank-based flagging: absolute probability thresholds do not transfer to
        batches of unseen accounts (scores sit far below the val-tuned cut), so
        alerts are the highest-scoring slice of each scored batch.
        """
        scored = self.score(tx)
        s = scored["graph_score"]
        cut = np.quantile(s, 1.0 - self.flag_rate)
        hit = scored[(s >= cut) & (s > 0)]
        # reasons need the feature matrix (score() returns only the score column)
        txs = tx.sort_values("ts", kind="stable").reset_index(drop=True)
        X = attach_graph_features(txs, account_graph_features(txs, self._train_suspicious))
        reasons_by_id = {tid: self._reasons(X.iloc[i])
                         for i, tid in enumerate(txs["tx_id"])}
        flags = []
        for _, r in hit.iterrows():
            flags.append(TxFlag(
                tx_id=str(r["tx_id"]), sender=str(r["src_acct"]),
                receiver=str(r["dst_acct"]), amount=float(r["amount_base"]),
                timestamp=str(r["ts"]), score=float(r["graph_score"]),
                reasons=reasons_by_id.get(r["tx_id"], [])))
        return flags

    def _reasons(self, r: pd.Series) -> list[str]:
        out = []
        if r.get("community_risk_src", 0) > 0.3:
            out.append(f"sender transacts with known-suspicious accounts "
                       f"({r['community_risk_src']:.0%} of counterparties)")
        if r.get("community_risk_dst", 0) > 0.3:
            out.append(f"receiver transacts with known-suspicious accounts "
                       f"({r['community_risk_dst']:.0%} of counterparties)")
        if r.get("dst_passthrough_ratio", 0) > 0.8 and r.get("dst_n_sent", 0) > 2:
            out.append("receiver rapidly forwards most funds it receives (pass-through)")
        if r.get("dst_fan_in_ratio", 0) > 0.8 and r.get("dst_n_received", 0) >= 5:
            out.append("receiver collects from many distinct senders (fan-in mule)")
        if r.get("src_fan_out_ratio", 0) > 0.8 and r.get("src_n_sent", 0) >= 5:
            out.append("sender splits funds across many receivers (fan-out)")
        if r.get("src_cnt_24h", 0) >= 10:
            out.append(f"sender burst: {int(r['src_cnt_24h'])} transfers in 24h")
        if r.get("amt_z_src", 0) > 3:
            out.append(f"amount {r['amt_z_src']:.1f} std above sender's own history")
        if r.get("is_reciprocal", 0) > 0:
            out.append("reverse transfer exists between the same accounts (2-node cycle)")
        if r.get("community_risk_2hop_src", 0) > 0.3:
            out.append("sender's counterparties themselves transact with "
                       "known-suspicious accounts (2-hop)")
        return out or ["graph model score elevated (network-shape anomaly)"]

    # ── persistence ───────────────────────────────────────────────────────
    def save(self, path: str | Path) -> Path:
        self._require_fit()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "model": self.model,
            "account_features": self.account_features_,
            "train_suspicious": sorted(getattr(self, "_train_suspicious", ())),
            "threshold": self.threshold,
            "flag_rate": self.flag_rate,
            "seed": self.seed,
            "manifest": self.manifest,
        }, path)
        path.with_suffix(".manifest.json").write_text(
            json.dumps(self.manifest, indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> "GraphIntelligenceAgent":
        blob = joblib.load(path)
        agent = cls(flag_threshold=blob["threshold"], seed=blob["seed"],
                    flag_rate=blob.get("flag_rate", 0.001))
        agent.model = blob["model"]
        agent.account_features_ = blob["account_features"]
        agent._train_suspicious = set(blob["train_suspicious"])
        agent.manifest = blob["manifest"]
        return agent

    def _require_fit(self) -> None:
        if self.model is None or self.account_features_ is None:
            raise RuntimeError("fit or load the graph model before scoring")
