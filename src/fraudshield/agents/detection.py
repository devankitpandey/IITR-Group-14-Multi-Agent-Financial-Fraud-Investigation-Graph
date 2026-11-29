
"""System A: Transaction-level Fraud Detection Agent.

Rules + supervised scikit-learn model (labels available in this prototype).
Emits TxFlag records with scores and human-readable reasons.
"""
from __future__ import annotations
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest
from ..features.engineering import engineer, FEATURES
from ..core.state import TxFlag

class FraudDetectionAgent:
    name = "Fraud Detection Agent"

    def __init__(self, flag_threshold: float = 0.50):
        self.threshold = flag_threshold
        self.model: GradientBoostingClassifier | None = None
        self.iso: IsolationForest | None = None

    def fit(self, train: pd.DataFrame):
        df = engineer(train.copy())
        # labels from the engineered frame: engineer() re-sorts rows by time
        y = (df["scenario"] != "normal").astype(int)
        X = df[FEATURES].fillna(0)
        self.model = GradientBoostingClassifier(random_state=0).fit(X, y)
        self.iso = IsolationForest(contamination=0.05, random_state=0).fit(X)
        return self

    def score(self, tx: pd.DataFrame) -> pd.DataFrame:
        """Return df + columns score_ml, score_iso, score, reasons[]."""
        df = engineer(tx.copy())
        X = df[FEATURES].fillna(0)
        df["score_ml"] = self.model.predict_proba(X)[:, 1]
        df["score_iso"] = -self.iso.decision_function(X)
        df["score_iso"] = np.clip((df["score_iso"] - df["score_iso"].min()) /
                                  np.ptp(df["score_iso"] + 1e-9), 0, 1)
        df["score"] = 0.7 * df["score_ml"] + 0.3 * df["score_iso"]
        df["reasons"] = df.apply(self._reasons, axis=1)
        return df

    def explain_features(self, feature_row: pd.Series) -> list[dict]:
        """Return SHAP feature contributions for the supervised model log-odds."""
        if self.model is None:
            raise RuntimeError("fit the detector before requesting explanations")
        try:
            import shap
        except ImportError as exc:
            raise ImportError(
                "SHAP explanations require the optional research extra: pip install -e .[research]"
            ) from exc

        values = feature_row.reindex(FEATURES).to_frame().T.fillna(0)
        explanation = shap.TreeExplainer(self.model)(values)
        contributions = np.asarray(explanation.values)
        if contributions.ndim == 3:
            contributions = contributions[0, :, -1]
        elif contributions.ndim == 2:
            contributions = contributions[0]
        else:
            raise ValueError(f"Unexpected SHAP output shape: {contributions.shape}")

        return sorted(
            [
                {"feature": feature, "value": float(values.iloc[0][feature]),
                 "contribution": float(contribution)}
                for feature, contribution in zip(FEATURES, contributions)
            ],
            key=lambda item: abs(item["contribution"]),
            reverse=True,
        )

    def _reasons(self, r) -> list[str]:
        out = []
        if r["amt_z_sender"] > 3: out.append(f"amount {r['amount']:.0f} is "
            f"{r['amt_z_sender']:.1f} std above sender's history")
        if r["sec_since_sender_prev"] < 7200 and r["amount"] > 3000:
            out.append("rapid large outbound transfer (<2h after previous)")
        if 0.7 <= r["amt_ratio_prev_in"] <= 1.1 and r["receiver_prev_amt"] > 3000:
            out.append("amount closely matches a recent inbound amount "
                       "(possible pass-through)")
        if r["near_10k"] == 1: out.append("amount just below a 10,000 reporting threshold")
        if r["sender_cnt_24h"] >= 5: out.append(f"unusual burst: {int(r['sender_cnt_24h'])} tx in 24h")
        if r["hour"] < 6 or r["hour"] > 22: out.append("activity at unusual hour")
        return out or ["model score elevated (ensemble anomaly vote)"]

    def run(self, tx: pd.DataFrame) -> list[TxFlag]:
        df = self.score(tx)
        out = []
        for _, r in df[df["score"] >= self.threshold].iterrows():
            out.append(TxFlag(tx_id=r["tx_id"], sender=r["sender"],
                              receiver=r["receiver"], amount=float(r["amount"]),
                              timestamp=str(r["timestamp"]), score=round(float(r["score"]), 3),
                              reasons=list(r["reasons"])))
        return out
