"""Screen 4: 4 · Multi-Agent Workflow."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ...services.investigation import investigate_case
from ..components import ACCENTS, kpi, chip, inr_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Multi-Agent Investigation Workflow", "Orchestrated agent pipeline with a bounded critic loop")
    pick = st.selectbox("Case seed", ctx.case_options() or ["(no flags)"])
    if pick not in ("(no flags)",) and ctx.flagged:
        tx_id = pick.split(" ")[0]
        if st.button("▶ Run investigation", type="primary"):
            with st.spinner("Supervisor routing agents…"):
                case, md, dt = investigate_case(ctx.sup, ctx.scored,
                                              ctx.df_all[ctx.df_all.split == "holdout"].assign(
                                                  _ts=pd.to_datetime(ctx.df_all[ctx.df_all.split == "holdout"].timestamp).astype("int64") // 10**9), tx_id)
            st.session_state["case"] = case
            st.session_state["md"] = md
            st.session_state["dt"] = dt
        if "case" in st.session_state:
            case = st.session_state["case"]
            st.markdown(f'{chip(f"Priority: {case.priority.value}", "red" if case.priority.value == "High" else "amber")}'
                        f'{chip(f"Approved: {case.critic_approved}", "green" if case.critic_approved else "amber")}'
                        f'{chip(f"Retries: {case.retry_count}", "blue")}'
                        f'{chip(f"{st.session_state.get("dt", 0):.1f}s", "violet")}', unsafe_allow_html=True)
            panel("Live Workflow Topology", f"{type(ctx.sup).__name__} — active flow")
            steps = [
                ("🟢", "Detection Agent", f"{len(case.flags)} flags ctx.scored (rules + GBM + IsoForest)"),
                ("🟢", "Graph Investigation", "; ".join(g.kind for g in case.graph_findings) or "no structure"),
                ("🟢", "Evidence / RAG Agent", f"{len(case.evidence)} cited sources retrieved"),
                ("🟢", "Risk Assessment", f"priority={case.priority.value} · {len(case.risk_indicators)} indicators"),
                ("🟢" if case.critic_approved else "🟠", "Critic Agent",
                 "approved" if case.critic_approved else f"{len(case.critic_issues)} issue(s) → reinvestigate"),
                ("🟢", "Report Agent", "evidence-backed report generated"),
            ]
            for ico, name, detail in steps:
                st.markdown(f'<div class="step"><div class="ico">{ico}</div>'
                            f'<div><b>{name}</b><div class="dim">{detail}</div></div></div>',
                            unsafe_allow_html=True)
            panel_end()
            panel("Agent Execution Trace", "Per-step outcome, duration, and work summary")
            trace = pd.DataFrame([entry.model_dump() for entry in case.agent_trace])
            if not trace.empty:
                trace["duration_ms"] = trace["duration_ms"].round(2)
                st.dataframe(trace, hide_index=True, width="stretch")
            else:
                st.info("No agent execution trace was recorded for this case.")
            st.caption(
                f"Case {case.case_id} · {len(case.flags)} flags · "
                f"{len(case.graph_findings)} graph findings · "
                f"{len(case.evidence)} evidence passages · "
                f"{case.retry_count} critic retries"
            )
            panel_end()
