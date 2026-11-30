"""Screen 2: 2 · Transaction Monitoring."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ..components import ACCENTS, kpi, chip, inr_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Transaction Monitoring", "Synthetic holdout monitoring and transaction risk analysis")
    fdf = pd.DataFrame([{**f.model_dump(), "scenario":
        ctx.scored.set_index("tx_id").scenario.get(f.tx_id, "?")} for f in ctx.flagged])
    c1, c2, c3, c4 = st.columns(4)
    high = fdf[fdf.score >= .8] if len(fdf) else fdf
    with c1: kpi("Flagged Transactions", len(fdf), f"threshold {ctx.thr:.2f}", "red")
    with c2: kpi("High Risk Alerts", len(high), "score ≥ 0.8", "amber")
    with c3: kpi("Under Review", len(fdf), "awaiting triage", "blue")
    with c4: kpi("Avg Risk Score", f"{fdf.score.mean():.0%}" if len(fdf) else "—",
                 "across flags", "violet")
    st.markdown("")
    cL, cR = st.columns([3, 2])
    with cL:
        panel("Flagged Transactions", "Select an alert in Transaction Analysis to inspect its details")
        if len(fdf):
            show = fdf.copy()
            show["risk"] = show.score.map(lambda score: f"{score:.0%}")
            show["amount"] = show.amount.map(lambda amount: inr_amount(amount, 2))
            show["time"] = pd.to_datetime(show.timestamp, format="mixed").dt.strftime("%b %d, %H:%M")
            show = show.rename(columns={"tx_id": "Transaction"})[
                ["Transaction", "sender", "receiver", "amount", "risk", "time", "scenario"]]
            st.dataframe(show, use_container_width=True, hide_index=True)
        else:
            st.info("No ctx.flagged transactions at this threshold.")
        panel_end()
    with cR:
        panel("Transaction Analysis", "Selected transaction detail")
        pick = st.selectbox("Transaction", [f"{f.tx_id} · {inr_amount(f.amount)}" for f in ctx.flagged] or ["(none)"])
        if pick != "(none)" and ctx.flagged:
            f = next(x for x in ctx.flagged if x.tx_id in pick)
            col = "red" if f.score >= .8 else "amber"
            st.markdown(f'## {f.score:.0%} {chip("High Risk" if f.score >= .8 else "Medium Risk", col)}',
                        unsafe_allow_html=True)
            st.markdown(f'<span class="mono dim">TXN-ID&nbsp;&nbsp;{f.tx_id}</span><br>'
                        f'<span class="mono dim">AMOUNT&nbsp;&nbsp;{inr_amount(f.amount, 2)}</span><br>'
                        f'<span class="mono dim">ROUTE&nbsp;&nbsp;&nbsp;{f.sender} → {f.receiver}</span><br>'
                        f'<span class="mono dim">TIME&nbsp;&nbsp;&nbsp;&nbsp;{f.timestamp}</span>',
                        unsafe_allow_html=True)
            st.markdown("**Risk factors**")
            for r in f.reasons:
                st.markdown(chip(r.split(":")[0][:18], "amber"), unsafe_allow_html=True)
            st.caption("Score = 0.7 × GBM + 0.3 × IsolationForest (ensemble)")
            with st.expander("SHAP explanation · supervised model contribution"):
                feature_row = ctx.scored.loc[ctx.scored.tx_id == f.tx_id].iloc[0]
                try:
                    explanation = ctx.sup.detector.explain_features(feature_row)
                except ImportError as exc:
                    st.info(str(exc))
                else:
                    explanation_df = pd.DataFrame(explanation[:8]).set_index("feature")
                    st.bar_chart(explanation_df["contribution"], horizontal=True)
                    st.caption(
                        "Positive values increase the supervised model's log-odds; "
                        "negative values decrease them. The anomaly component is not explained here."
                    )
        panel_end()
