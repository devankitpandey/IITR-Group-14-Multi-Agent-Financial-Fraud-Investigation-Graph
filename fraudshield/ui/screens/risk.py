"""Screen 6: 6 · Risk & Explainability."""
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
    screen_header("Risk Assessment & Explainability", "Explainable priority indicators · no opaque score without reasons")
    pick = st.selectbox("Case seed", ctx.case_options() or ["(no flags)"])
    if pick != "(no flags)" and ctx.flagged:
        tx_id = pick.split(" ")[0]
        if st.button("Assess risk", type="primary"):
            case, md, dt = investigate_case(ctx.sup, ctx.scored, ctx.df_all[ctx.df_all.split == "holdout"], tx_id)
            st.session_state["case"] = case; st.session_state["md"] = md
        if "case" in st.session_state:
            case = st.session_state["case"]
            col = "red" if case.priority.value == "High" else "amber"
            c1, c2 = st.columns([1, 2])
            with c1:
                panel("Case Priority", "")
                st.markdown(f'<div style="text-align:center;font-size:52px;'
                            f'font-weight:800;color:{ACCENTS[col]}">{case.priority.value.upper()}</div>',
                            unsafe_allow_html=True)
                st.markdown('<div class="dim" style="text-align:center">risk level</div>',
                            unsafe_allow_html=True)
                panel_end()
            with c2:
                panel("Risk Indicators (contributions)", "")
                for ind in case.risk_indicators:
                    st.markdown(chip(ind, "red" if any(k in ind for k in ("chain", "circular"))
                                     else "amber"), unsafe_allow_html=True)
                for ind in case.uncertainties:
                    st.markdown(chip("⚠ " + ind, "amber"), unsafe_allow_html=True)
                panel_end()
            panel("Explainability — model signals per ctx.flagged transaction", "")
            rows = []
            for f in case.flags:
                rows.append({"tx": f.tx_id, "score": f.score, "signals": "; ".join(f.reasons)})
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            panel_end()
