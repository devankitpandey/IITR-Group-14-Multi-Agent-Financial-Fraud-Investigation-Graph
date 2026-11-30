"""Screen 9: 9 · Model Performance."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ...evaluation.model_comparison import write_model_comparison
from ..components import ACCENTS, kpi, chip, inr_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Model Performance & Evaluation", "System A vs B vs C · same held-out labeled scenarios")
    ev_path = "reports/evaluation.json"
    cL, cR = st.columns([3, 2])
    with cL:
        panel("Detection Quality — Comparable Metrics", "Transaction precision, recall, and F1")
        import matplotlib.pyplot as plt
        ev = ctx.scored_eval                      # rows meant to be scored only
        y_true = ev["suspicious"].astype(int).values
        y_a = (ev["score"] >= ctx.thr).astype(int).values
        import networkx as nx
        ids = {f.tx_id for f in ctx.flagged}
        sub = ctx.scored[ctx.scored.tx_id.isin(ids)]
        G = nx.Graph(); G.add_edges_from(zip(sub.sender, sub.receiver))
        sus = set().union(*[c for c in nx.connected_components(G) if len(c) >= 3]) if len(G) else set()
        y_b = ev.apply(lambda r: int(r.sender in sus or r.receiver in sus), axis=1).values
        def m(y):
            tp = int(((y == 1) & (y_true == 1)).sum()); fp = int(((y == 1) & (y_true == 0)).sum())
            fn = int(((y == 0) & (y_true == 1)).sum())
            p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
            return p, r, 2 * p * r / max(p + r, 1e-9)
        names = ["A · Tx-only", "B · +Graph"]
        data = np.array([m(y_a), m(y_b)])
        fig, ax = plt.subplots(figsize=(9, 4.2), facecolor="none")
        x = np.arange(len(names)); w = 0.25
        for i, (lbl, col) in enumerate(zip(["Precision", "Recall", "F1"],
                                           ["#10B981", "#3B82F6", "#F59E0B"])):
            ax.bar(x + (i - 1) * w, data[:, i], w, label=lbl, color=col)
        ax.set_xticks(x); ax.set_xticklabels(names, color="#172033")
        ax.set_facecolor("none"); ax.tick_params(colors="#64748B")
        ax.legend(facecolor="none", labelcolor="#172033", frameon=False)
        ax.set_ylim(0, 1.1)
        st.pyplot(fig)
        st.caption("System C case-quality measures are reported separately and are not detection metrics.")
        panel_end()
    with cR:
        panel("Confusion Matrix", f"threshold {ctx.thr:.2f} · rows: actual, columns: predicted")
        for name, predictions in [("System A · Tx-only", y_a),
                                  ("System B · +Graph", y_b)]:
            st.markdown(f"**{name}**")
            cm = np.array([
                [int(((y_true == 0) & (predictions == 0)).sum()),
                 int(((y_true == 0) & (predictions == 1)).sum())],
                [int(((y_true == 1) & (predictions == 0)).sum()),
                 int(((y_true == 1) & (predictions == 1)).sum())],
            ])
            fig, ax = plt.subplots(figsize=(4.2, 3.0), facecolor="none")
            ax.imshow(cm, cmap="Blues")
            for (i, j), value in np.ndenumerate(cm):
                ax.text(j, i, str(value), ha="center", va="center",
                        color="#FFFFFF" if value > cm.max() / 2 else "#172033",
                        fontsize=16, fontweight="bold")
            ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
            ax.set_xticklabels(["Normal", "Suspicious"], color="#172033")
            ax.set_yticklabels(["Normal", "Suspicious"], color="#172033")
            ax.set_xlabel("Predicted", color="#64748B")
            ax.set_ylabel("Actual", color="#64748B")
            ax.set_facecolor("none")
            st.pyplot(fig)
        panel_end()
        panel("System C — Investigation Quality", "")
        if os.path.exists(ev_path):
            with open(ev_path, encoding="utf-8") as f:
                c = json.load(f)["system_C_fraudshield"]
            q1, q2 = st.columns(2)
            q1.metric("Citation correctness", f'{c["citation_correctness"]:.1%}')
            q2.metric("Evidence completeness", f'{c["evidence_completeness"]:.1%}')
            q1, q2 = st.columns(2)
            q1.metric("Fully supported cases", f'{c["both"]:.1%}')
            q2.metric("Cases evaluated", f'{c["cases"]:,}')
            st.caption(
                f'Avg. retries: {c["avg_retries"]:.2f} · '
                f'Avg. case time: {c["avg_case_time_s"]:.2f}s · '
                f'Estimated LLM cost: ${c["est_llm_cost_usd"]:.4f}'
            )
        else:
            st.info("System C case-quality results are not available yet.")
        panel_end()
        panel("Classifier Benchmark", "Logistic Regression, Random Forest, and optional XGBoost · same holdout and features")
        if st.button("Run classifier comparison", key="run_model_comparison"):
            with st.spinner("Training comparable classifier baselines…"):
                train = ctx.df_all[ctx.df_all["split"] == "dev"]
                holdout = ctx.df_all[ctx.df_all["split"] == "holdout"]
                result = write_model_comparison(train, holdout)
            st.session_state["model_comparison"] = result
        comparison = st.session_state.get("model_comparison")
        if comparison:
            rows = []
            for model in comparison["models"]:
                if model["status"] == "available":
                    rows.append({key: model[key] for key in
                                 ("name", "precision", "recall", "f1", "roc_auc",
                                  "average_precision", "fit_seconds")})
                else:
                    st.info(f'{model["name"]} unavailable. {model["reason"]}')
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.caption(
                f'{comparison["holdout_transactions"]:,} holdout transactions · '
                f'fixed threshold {comparison["threshold_policy"]}. '
                "These are transaction classifiers, separate from the production anomaly ensemble."
            )
        else:
            st.caption("Run the benchmark to generate reports/model_comparison.json.")
        panel_end()
        panel("Evaluation Controls", "")
        st.caption("Threshold changes recompute A/B live. Full three-system run:")
        st.code("python scripts/run_evaluation.py", language="bash")
        panel_end()
