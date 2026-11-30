"""Screen 8: 8 · Investigation Report."""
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
    screen_header("Investigation Report", "Human-reviewable, evidence-backed case report")
    pick = st.selectbox("Case seed", ctx.case_options() or ["(no flags)"])
    if pick != "(no flags)" and ctx.flagged:
        tx_id = pick.split(" ")[0]
        if st.button("Generate report", type="primary"):
            case, md, dt = investigate_case(ctx.sup, ctx.scored, ctx.df_all[ctx.df_all.split == "holdout"], tx_id)
            st.session_state["case"] = case; st.session_state["md"] = md
        if "md" in st.session_state:
            st.download_button("⬇ Download report (.md)", st.session_state["md"],
                               file_name=f"{st.session_state['case'].case_id}.md")
            panel(f"Case Report — {st.session_state['case'].case_id}",
                  "Not a definitive fraud finding — refer for human investigation")
            st.markdown(st.session_state["md"])
            panel_end()
