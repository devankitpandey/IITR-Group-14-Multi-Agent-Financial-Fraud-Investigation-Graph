
"""FraudShield AI — 10-Screen Investigation Dashboard (entry point).

Run with either of:
    streamlit run fraudshield/app.py
    streamlit run fraudshield/ui/app.py

Screens:
 1 Executive Dashboard        6 Risk & Explainability
 2 Transaction Monitoring     7 Critic & Evidence Validation
 3 Graph Intelligence         8 Investigation Report
 4 Multi-Agent Workflow       9 Model Performance & Evaluation
 5 Fraud Knowledge Base (RAG) 10 Investigator Review
"""
from __future__ import annotations
from html import escape
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import streamlit as st

from fraudshield.core.config import get_settings
from fraudshield.core.logging import setup_logging
from fraudshield.data.sources import get_source
from fraudshield.services.investigation import load_data
from .theme import inject_theme
from . import components
from .screens import PAGES

setup_logging(get_settings().log_level)


@st.cache_resource(show_spinner="Loading model & data…")
def load():
    from fraudshield.agents.orchestration import get_supervisor
    df = load_data()                      # source chosen by FRAUDSHIELD_DATA_SOURCE
    train, hold = df[df.split == "dev"], df[df.split == "holdout"]
    sup = get_supervisor().fit_detector(train)
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    scored["suspicious"] = scored["scenario"] != "normal"
    flags = sup.detector.run(hold)
    return sup, df, scored, flags


@st.cache_resource(show_spinner="Loading knowledge base…")
def load_rag():
    from fraudshield.agents.rag import RAGAgent
    return RAGAgent(get_settings().kb_dir)


_PAGE_GROUPS = {
    "Home": [
        ("Summary", "1 · Executive Dashboard"),
        ("Metrics", "9 · Model Performance"),
    ],
    "Alerts": [
        ("Alerts", "2 · Transaction Monitoring"),
        ("Queue", "10 · Investigator Review"),
    ],
    "Cases": [
        ("Graph", "3 · Graph Intelligence"),
        ("Agents", "4 · Multi-Agent Workflow"),
        ("Reports", "8 · Investigation Report"),
    ],
    "Insight": [
        ("RAG", "5 · Fraud Knowledge Base (RAG)"),
        ("Risk", "6 · Risk & Explainability"),
    ],
    "Review": [
        ("Evidence", "7 · Critic & Evidence Validation"),
    ],
}


def main() -> None:
    st.set_page_config(page_title="FraudShield AI", page_icon="🛡", layout="wide")
    inject_theme()

    sup, df_all, scored, flags = load()
    rag = load_rag()
    source_label = get_source().describe()["label"]
    # metrics count only rows that are meant to be scored (processed data: see notebook 02 step 6)
    scored_eval = scored[~scored["eval_exclude"].astype(bool)]

    def case_options():
        out = []
        for flag in flags[:200]:
            row = scored[scored.tx_id == flag.tx_id]
            label = row["scenario"].iloc[0] if len(row) else "?"
            out.append(f"{flag.tx_id} · {label} · {components.inr_amount(flag.amount)}")
        return out

    st.sidebar.markdown(
        '<div class="brand-strip"><div class="brand-mark">F</div><div>'
        '<div class="brand-name">FRAUDSHIELD</div>'
        '<div class="brand-sub">FINANCIAL INTELLIGENCE</div></div></div>',
        unsafe_allow_html=True)
    st.sidebar.markdown(
        '<div class="sidebar-system-card">'
        '<div class="sidebar-card-heading"><span class="status-pulse"></span>'
        '<span>PLATFORM STATUS</span><strong>OPERATIONAL</strong></div>'
        '<div class="sidebar-system-row"><span>Orchestration</span><b>'
        f'{escape(type(sup).__name__)}</b></div>'
        '<div class="sidebar-system-row"><span>Knowledge retrieval</span><b>'
        f'{escape(str(rag.backend))}</b></div>'
        '</div><div class="sidebar-section-label">TRIAGE CONTROL</div>',
        unsafe_allow_html=True)
    st.markdown(
        '<div class="brand-strip"><div class="brand-mark">F</div><div>'
        '<div class="brand-name">FRAUDSHIELD <span style="color:#70839c;font-weight:500">/ INVESTIGATION CONSOLE</span></div>'
        '<div class="brand-sub">EXPLAINABLE FRAUD DETECTION · HUMAN-LED REVIEW</div></div>'
        '<div class="system-status"><span>●</span> SYSTEM READY</div></div>',
        unsafe_allow_html=True)
    st.markdown('<div class="section-label">Workspace</div>', unsafe_allow_html=True)
    section = st.segmented_control(
        "Workspace", list(_PAGE_GROUPS), default="Home",
        label_visibility="collapsed", key="workspace_nav", width="stretch")
    section = section or "Home"
    views = _PAGE_GROUPS[section]
    view_labels = [label for label, _ in views]
    selected_view = st.segmented_control(
        "Workspace views", view_labels, default=view_labels[0],
        label_visibility="collapsed", key=f"view_nav_{section}", width="stretch")
    selected_view = selected_view or view_labels[0]
    page = dict(views)[selected_view]

    thr = st.sidebar.slider("Flag threshold", 0.0, 1.0, float(sup.s.flag_threshold), 0.05)
    sup.detector.threshold = thr
    flagged = [flag for flag in flags if flag.score >= thr]
    exposure = sum(flag.amount for flag in flagged)
    st.sidebar.markdown(
        '<div class="sidebar-queue-card">'
        '<div class="sidebar-card-heading"><span>LIVE REVIEW QUEUE</span>'
        '<span class="queue-live">LIVE</span></div>'
        '<div class="sidebar-queue-stats">'
        f'<div><strong>{len(flagged):,}</strong><span>active alerts</span></div>'
        f'<div><strong>{escape(components.inr_compact(exposure))}</strong><span>flagged exposure</span></div>'
        '</div><div class="sidebar-policy">'
        '<span class="policy-icon">i</span><span>Threshold adjusts alert triage only. '
        'Every case requires human review.</span></div></div>'
        f'<div class="sidebar-footnote">ACADEMIC PROTOTYPE <span>·</span> {escape(source_label.upper())}</div>',
        unsafe_allow_html=True)

    components.section = section
    ctx = SimpleNamespace(sup=sup, df_all=df_all, scored=scored, scored_eval=scored_eval,
                          source_label=source_label, flags=flags,
                          rag=rag, thr=thr, flagged=flagged, case_options=case_options)
    PAGES[page](ctx)


if __name__ == "__main__":
    main()
