"""Screen 1: 1 · Executive Dashboard."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ..components import ACCENTS, kpi, chip, inr_amount, inr_compact, panel, panel_end, screen_header


def render(ctx):
    screen_header("Executive Dashboard", "Holdout detection metrics and model performance")
    y_true = ctx.scored_eval["suspicious"].astype(int).values
    y_pred = (ctx.scored_eval["score"] >= ctx.thr).astype(int).values
    tp = int(((y_pred == 1) & (y_true == 1)).sum()); fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
    flagged_value = sum(f.amount for f in ctx.flagged)
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: kpi("Flagged Value", inr_compact(flagged_value), "exposure flagged for review", "red")
    with c2: kpi("Active Alerts", f"{len(ctx.flagged):,}", "at current threshold · not blocked", "amber")
    with c3: kpi("Detection Rate", f"{rec:.1%}", f"recall @ {ctx.thr:.2f}", "green")
    with c4: kpi("Precision", f"{prec:.1%}", f"holdout @ {ctx.thr:.2f}", "blue")
    with c5: kpi("Transactions Scored", f"{len(ctx.scored_eval):,}", f"holdout · {ctx.source_label}", "violet")
    st.markdown("")
    cA, cB = st.columns([2, 1])
    with cA:
        panel("Detection Timeline", "Flagged alert volume by hour · holdout transactions")
        tmp = ctx.scored.copy()
        tmp["hour"] = pd.to_datetime(tmp.timestamp).dt.floor("h")
        tl = tmp.groupby("hour").agg(
            flagged=("score", lambda scores: int((scores >= ctx.thr).sum()))).reset_index()
        import matplotlib.dates as mdates
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(9, 3.2), facecolor="#101a29")
        ax.set_facecolor("#101a29")
        ax.plot(tl["hour"], tl["flagged"], color=ACCENTS["red"], linewidth=1.8)
        ax.fill_between(tl["hour"], tl["flagged"], color=ACCENTS["red"], alpha=.12)
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax.tick_params(colors="#91a1b8", labelsize=9)
        ax.grid(axis="y", color="#26364b", linewidth=.7)
        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color("#26364b")
        ax.set_ylabel("Flagged transactions", color="#91a1b8", fontsize=9)
        fig.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
        st.caption(f"{len(ctx.scored):,} synthetic holdout transactions monitored")
        panel_end()
    with cB:
        panel("Flagged Exposure by Scenario", "Synthetic labels include normal cases and false positives")
        fdf = pd.DataFrame([f.model_dump() for f in ctx.flagged]) if ctx.flagged else pd.DataFrame(
            columns=["tx_id"])
        if len(fdf):
            m = ctx.scored.set_index("tx_id")
            fdf["scenario"] = fdf.tx_id.map(m["scenario"])
            bypat = fdf.groupby("scenario").amount.sum().sort_values(ascending=False)
            total = bypat.sum()
            colors = ["red", "amber", "violet", "blue", "green"]
            for i, (name, amt) in enumerate(bypat.items()):
                pct = amt / total * 100
                st.markdown(f'{chip(name, colors[i % 5])} **{inr_compact(amt)}** '
                            f'<span class="dim">({pct:.0f}%)</span>', unsafe_allow_html=True)
                st.progress(min(pct / 100, 1.0))
        else:
            st.info("No flags at this threshold.")
        panel_end()
    c1, c2, c3 = st.columns(3)
    with c1:
        panel("ML Model Health", "Holdout metrics — GradientBoosting + IsolationForest")
        f1 = 2 * prec * rec / max(prec + rec, 1e-9)
        m1, m2 = st.columns(2)
        m1.metric("Precision", f"{prec:.1%}"); m2.metric("Recall", f"{rec:.1%}")
        m3, m4 = st.columns(2)
        m3.metric("F1", f"{f1:.1%}"); m4.metric("Flags", len(ctx.flagged))
        panel_end()
    with c2:
        panel("Recent High-Risk Alerts", "Latest transactions ctx.flagged for human review")
        for f in ctx.flagged[:5]:
            st.markdown(f'<span class="mono">{f.tx_id}</span> — **{inr_amount(f.amount)}** '
                        f'{chip(f"{f.score:.0%}", "red" if f.score > .8 else "amber")}',
                        unsafe_allow_html=True)
        if not ctx.flagged: st.info("None")
        panel_end()
    with c3:
        panel("System Status", "")
        st.markdown(f'{chip("● Detection Agent — active", "green")}'
                    f'{chip("● Graph Agent — active", "green")}'
                    f'{chip(f"● RAG — {ctx.rag.backend}", "green")}'
                    f'{chip(f"● Orchestrator — {type(ctx.sup).__name__}", "blue")}',
                    unsafe_allow_html=True)
        st.caption(f"Data: {ctx.source_label} · no automated blocking · human review required")
        panel_end()
