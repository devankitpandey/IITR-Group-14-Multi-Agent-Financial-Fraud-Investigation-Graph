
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
from fraudshield.services.investigation import load_data, load_uploaded
from .theme import inject_theme
from . import components
from .screens import PAGES

setup_logging(get_settings().log_level)


@st.cache_resource(show_spinner="Loading model & data…")
def load(source: str = "bundled", tx_bytes: bytes | None = None,
         acct_bytes: bytes | None = None):
    from fraudshield.agents.orchestration import get_supervisor
    import io
    sup = get_supervisor()
    if source == "upload" and tx_bytes:
        # User data is unlabeled: the detector is trained on the bundled
        # synthetic dev split and the upload is scored as new (holdout) data.
        train = load_data()
        train = train[train.split == "dev"]
        upload, _ = load_uploaded(io.BytesIO(tx_bytes),
                                  io.BytesIO(acct_bytes) if acct_bytes else None)
        df = upload
        hold = upload
    else:
        df = load_data()                  # source chosen by FRAUDSHIELD_DATA_SOURCE
        train, hold = df[df.split == "dev"], df[df.split == "holdout"]
    sup.fit_detector(train)
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    scored["suspicious"] = ((scored["scenario"] != "normal") &
                            (scored["scenario"] != "unlabeled"))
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

    # ---- data source: values come from the picker/uploaders rendered at the
    # bottom of the sidebar (session state persists them across reruns) ----
    source = st.session_state.get("data_source_nav") or "Bundled dataset"
    up_tx = st.session_state.get("ds_tx_file")
    up_acct = st.session_state.get("ds_acct_file")
    tx_bytes = acct_bytes = None
    if source == "Upload CSVs" and up_tx is not None:
        tx_bytes = up_tx.getvalue()
        acct_bytes = up_acct.getvalue() if up_acct else None
        try:
            import io
            _, notes = load_uploaded(io.BytesIO(tx_bytes),
                                     io.BytesIO(acct_bytes) if acct_bytes else None)
            for note in notes:
                st.sidebar.caption("• " + note)
        except ValueError as e:
            st.error(str(e))
            st.stop()
    need_upload = source == "Upload CSVs" and tx_bytes is None

    if not need_upload:
        sup, df_all, scored, flags = load(
            "upload" if tx_bytes is not None else "bundled", tx_bytes, acct_bytes)
        rag = load_rag()
        # guard: a cached resource from an older RAGAgent build lacks hot-reload
        if getattr(rag, "reload_if_changed", None) and rag.reload_if_changed():
            st.toast("Knowledge base updated — index reloaded.", icon="📚")
        source_label = ("Uploaded CSV" if tx_bytes is not None
                        else get_source().describe()["label"])
        exclude = scored.get("eval_exclude", pd.Series(False, index=scored.index)).astype(bool)
        scored_eval = scored.loc[~exclude & (scored["scenario"] != "unlabeled")]
        # ---- display: currency (auto-detect, or force INR / USD) ----
        cur = st.session_state.get("currency_sel") or "Auto-detect"
        if cur.startswith("\u20B9"):
            components.set_currency("\u20B9")
        elif cur.startswith("$"):
            components.set_currency("$")
        else:
            components.set_currency_from(df_all)
    else:
        sup = df_all = scored = flags = rag = None
        scored_eval = pd.DataFrame()
        source_label = get_source().describe()["label"]

    def case_options():
        out = []
        for flag in flags[:200]:
            row = scored[scored.tx_id == flag.tx_id]
            label = row["scenario"].iloc[0] if len(row) else "?"
            out.append(f"{flag.tx_id} · {label} · {components.usd_amount(flag.amount)}")
        return out

    # ---- sidebar (top → bottom): brand, status, triage, queue, data source ----
    st.sidebar.markdown(
        '<div class="brand-strip"><div class="brand-mark">F</div><div>'
        '<div class="brand-name">FRAUDSHIELD</div>'
        '<div class="brand-sub">FINANCIAL INTELLIGENCE</div></div></div>',
        unsafe_allow_html=True)
    graph_model = getattr(sup, "graph_model", None) if sup else None
    graph_status = (f"LOADED · {len(graph_model.account_features_):,} accounts"
                    if graph_model is not None else "NOT LOADED")
    dataset_desc = get_source().describe()
    st.sidebar.markdown(
        '<div class="sidebar-system-card">'
        '<div class="sidebar-card-heading"><span class="status-pulse"></span>'
        '<span>PLATFORM STATUS</span><strong>OPERATIONAL</strong></div>'
        '<div class="sidebar-system-row"><span>Orchestration</span><b>'
        f'{escape(type(sup).__name__) if sup else "—"}</b></div>'
        '<div class="sidebar-system-row"><span>Knowledge retrieval</span><b>'
        f'{escape(str(rag.backend)) if rag else "—"}</b></div>'
        '<div class="sidebar-system-row"><span>Kaggle graph model</span><b>'
        f'{escape(graph_status)}</b></div>'
        '<div class="sidebar-system-row"><span>Default dataset</span><b>'
        f'{escape(source_label)}</b></div>'
        '<div class="sidebar-system-row"><span>Dataset location</span><b>'
        f'{escape(str(dataset_desc["location"]))}</b></div>'
        '</div><div class="sidebar-section-label">TRIAGE CONTROL</div>',
        unsafe_allow_html=True)
    st.markdown(
        '<div class="brand-strip"><div class="brand-mark">F</div><div>'
        '<div class="brand-name">FRAUDSHIELD <span style="color:#a0aec0;font-weight:500">/ INVESTIGATION CONSOLE</span></div>'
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

    if sup is not None:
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
            f'<div><strong>{components.usd_amount(exposure)}</strong><span>flagged exposure</span></div>'
            '</div><div class="sidebar-policy">'
            '<span class="policy-icon">i</span><span>Threshold adjusts alert triage only. '
            'Every case requires human review.</span></div></div>'
            f'<div class="sidebar-footnote">ACADEMIC PROTOTYPE <span>·</span> {escape(source_label.upper())}</div>',
            unsafe_allow_html=True)
    else:
        thr, flagged = 0.5, []

    # ---- data source picker lives at the bottom of the sidebar ----
    st.sidebar.markdown('<div class="sidebar-section-label">DATA SOURCE</div>',
                        unsafe_allow_html=True)
    st.sidebar.segmented_control(
        "Data source", ["Bundled dataset", "Upload CSVs"],
        default="Bundled dataset", key="data_source_nav")
    if source == "Upload CSVs":
        st.sidebar.file_uploader(
            "transactions.csv", type="csv", key="ds_tx_file",
            help="Required columns: sender, receiver, amount, timestamp")
        st.sidebar.file_uploader(
            "accounts.csv (optional)", type="csv", key="ds_acct_file",
            help="Optional; used to check account coverage")
        if need_upload:
            st.info("Upload a transactions CSV to investigate your own data, "
                    "or switch back to the bundled dataset below.")
    if df_all is not None:
        st.sidebar.markdown('<div class="sidebar-section-label">DISPLAY</div>',
                            unsafe_allow_html=True)
        st.sidebar.selectbox(
            "Currency", ["Auto-detect", "\u20B9 INR (rupees)", "$ USD (dollars)"],
            key="currency_sel")

    if need_upload:
        return

    components.section = section
    ctx = SimpleNamespace(sup=sup, df_all=df_all, scored=scored, scored_eval=scored_eval,
                          source_label=source_label, flags=flags,
                          rag=rag, thr=thr, flagged=flagged, case_options=case_options)
    PAGES[page](ctx)


if __name__ == "__main__":
    main()
