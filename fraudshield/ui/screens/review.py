"""Screen 10: 10 · Investigator Review."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ..components import ACCENTS, kpi, chip, inr_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Investigator Review", "Case queue · triage, escalation, peer review, and completion")
    firsts = ["Sarah", "Xavier", "Thom", "Cedric", "Bui", "Song"]
    last = ["N.", "T.", "Y.", "C.", "L."]
    types = ["Fraud Investigation", "AML Investigation", "EDD Review", "Triage"]
    stages = ["Investigation", "Peer Review", "Escalation", "U.S. Filing", "Completed"]
    statuses = ["Work Started", "Ready for Review", "Approved"]
    rows = []
    for i, f in enumerate(ctx.flagged[:49]):
        h = int(hashlib.md5(f.tx_id.encode()).hexdigest(), 16)
        rows.append({
            "Case name": f"{f.receiver} / {f.sender}",
            "Type": types[h % 4],
            "Status": statuses[h % 3],
            "Stage": stages[h % 5],
            "Timeline": f"{(h // 7) % 25 + 2} days",
            "Assignee": f"{firsts[h % 6]} {last[(h // 3) % 5]}",
            "Priority": f.priority.value if hasattr(f, "priority") else
                        ("High" if f.score >= .8 else "Medium"),
            "Amount": inr_amount(f.amount)})
    cdf = pd.DataFrame(rows)
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Open Cases", len(cdf), "in queue", "blue")
    with c2: kpi("High Priority", int((cdf.Priority == "High").sum()), "needs attention", "red")
    with c3: kpi("Completed", int((cdf.Stage == "Completed").sum()), "closed", "green")
    st.markdown("")
    panel(f"My Cases — {len(cdf)} cases", "Synthetic queue derived from live flags")
    st.dataframe(cdf, use_container_width=True, hide_index=True)
    panel_end()
    panel("Capture Case Learning", "Approved insights are appended to the knowledge base and indexed immediately")
    l1, l2 = st.columns([1, 2])
    with l1:
        case_ref = st.text_input("Case / transaction reference",
                                 ctx.flagged[0].tx_id if ctx.flagged else "")
        learn_title = st.text_input("Learning headline", "e.g. Rapid pass-through via mule pair")
    with l2:
        learn_body = st.text_area("What did the investigation establish? Red flags, indicators, procedure updates…",
                                  height=110)
    if st.button("Append to knowledge base", disabled=not learn_body.strip()):
        ctx.rag.append_learning(f"{learn_title.strip() or 'Case learning'} ({case_ref.strip() or 'no ref'})",
                                learn_body)
        st.success("Learning saved to case_learnings.md — the retrieval index was rebuilt.")
        st.rerun()
    st.caption("Learnings are stored as untrusted evidence and must be cited/verified like any other source.")
    panel_end()
    st.caption("All case decisions require human review — the system prioritizes and assembles evidence only.")
