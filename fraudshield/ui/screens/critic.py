"""Screen 7: 7 · Critic & Evidence Validation."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ...services.investigation import investigate_case
from ..components import ACCENTS, kpi, chip, usd_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Critic & Evidence Validation", "Claim discipline · citations must support the evidence chain")
    pick = st.selectbox("Case seed", ctx.case_options() or ["(no flags)"])
    if pick != "(no flags)" and ctx.flagged:
        tx_id = pick.split(" ")[0]
        if st.button("Run validation", type="primary"):
            case, md, dt = investigate_case(ctx.sup, ctx.scored, ctx.df_all[ctx.df_all.split == "holdout"], tx_id)
            st.session_state["case"] = case; st.session_state["md"] = md
        if "case" in st.session_state:
            case = st.session_state["case"]
            n_major = sum(1 for i in case.critic_issues if i.severity == "major")
            trust = 100 - 25 * case.retry_count - 15 * n_major
            trust = max(trust, 0)
            c1, c2, c3, c4 = st.columns(4)
            with c1: kpi("Chain Trust Score", f"{trust}/100", "verification complete", "blue")
            with c2: kpi("Verified", len(case.evidence), "cited sources", "green")
            with c3: kpi("Flagged", n_major, "major critic issues", "amber")
            with c4: kpi("Retries", case.retry_count, f"bounded at {ctx.sup.s.max_critic_retries}", "violet")
            st.markdown("")
            cL, cR = st.columns(2)
            with cL:
                panel("Critic Findings", "gaps, contradictions, unsupported claims")
                if case.critic_issues:
                    for i in case.critic_issues:
                        kind = "red" if i.severity == "major" else "amber"
                        st.markdown(f'{chip(i.kind.upper(), kind)} {i.detail}', unsafe_allow_html=True)
                else:
                    st.markdown(chip("NO ISSUES — evidence chain approved", "green"),
                                unsafe_allow_html=True)
                panel_end()
            with cR:
                panel("Vault Record", "audit trail")
                rec = {"trace_id": hashlib.sha1(case.case_id.encode()).hexdigest()[:12],
                       "framework": "langgraph" if "LangGraph" in type(ctx.sup).__name__ else "builtin",
                       "steps": 6 + case.retry_count * 3,
                       "trust_score": trust / 100, "critic_retries": case.retry_count,
                       "approved": case.critic_approved}
                st.json(rec)
                panel_end()
