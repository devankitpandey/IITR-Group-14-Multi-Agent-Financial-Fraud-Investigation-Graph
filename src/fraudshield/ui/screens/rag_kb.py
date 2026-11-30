"""Screen 5: 5 · Fraud Knowledge Base (RAG)."""
from __future__ import annotations

import html
import re

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ...evaluation.rag_quality import write_rag_quality
from ..components import ACCENTS, kpi, chip, inr_amount, panel, panel_end, screen_header


def _plain_excerpt(text: str, section: str = "") -> str:
    lines = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text).splitlines()
    lines = [re.sub(r"(\*\*|__|`)", "", line).strip() for line in lines]
    if lines and lines[0].casefold() == section.strip().casefold():
        lines = lines[1:]
    return html.escape(" ".join(" ".join(lines).split()))


def _fetch_page_text(url: str, timeout: int = 20) -> tuple[str, str]:
    """Fetch a web page and return (plain text, title). Stdlib only."""
    from urllib.request import Request, urlopen
    req = Request(url, headers={"User-Agent": "FraudShieldAI-KB-Ingest/1.0"})
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read(2_000_000).decode("utf-8", errors="replace")
    m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
    title = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else ""
    text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"(?s)<!--.*?-->", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text, title


def render(ctx):
    screen_header("Fraud Knowledge Base (RAG)", f"Retrieval backend: {ctx.rag.backend} · curated typologies and procedures")
    stats = ctx.rag.index_stats()
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Indexed Documents", len(stats["sources"]), "markdown sources", "blue")
    with c2: kpi("Chunks", stats["docs"], "sections indexed", "violet")
    with c3: kpi("Backend", ctx.rag.backend.upper(), "auto-selected", "green")
    st.markdown("")
    cL, cR = st.columns([2, 3])
    with cL:
        panel("Source Documents", "Knowledge base inventory")
        for s in stats["sources"]:
            st.markdown(f'📄 **{s}.md**')
        st.markdown('<div class="dim mono">data/knowledge_base/</div>', unsafe_allow_html=True)
        panel_end()
        panel("Document Chunks", "Sampled sections in the index")
        for d in ctx.rag.index.docs[:4]:
            st.markdown(
                f'<div class="rag-chunk">'
                f'<div class="rag-citation">{html.escape(d.source_id)}'
                f' <span>§ {html.escape(d.section)}</span></div>'
                f'<div class="rag-excerpt">{_plain_excerpt(d.text[:180], d.section)}…</div>'
                f'</div>',
                unsafe_allow_html=True)
        panel_end()
    with cR:
        panel("AI-Guided Retrieval", "Ask an investigation question — answers cite sources")
        q = st.text_input("Question", "rapid pass-through layering indicators")
        if q:
            hits = ctx.rag.retrieve([q], k=3)
            st.markdown("**Retrieved passages**")
            for h in hits:
                st.markdown(
                    f'<div class="rag-passage">'
                    f'<div class="rag-citation">{html.escape(h.source_id)}'
                    f' <span>§ {html.escape(h.section)}</span></div>'
                    f'<div class="rag-excerpt">{_plain_excerpt(h.excerpt, h.section)}</div>'
                    f'</div>',
                    unsafe_allow_html=True)
            if not hits:
                st.info("No passage above similarity threshold.")
        st.caption("Retrieved documents are treated as untrusted evidence and verified by the Critic.")
        panel_end()
        panel("Manage Knowledge Base", "Changes are saved to disk and indexed immediately — no restart needed")
        tab_add, tab_url, tab_del = st.tabs(["➕ New document", "🌐 Ingest URL", "🗑 Delete"])
        with tab_add:
            with st.form("kb_new_doc", clear_on_submit=True):
                title = st.text_input("Document title", "new_typology")
                body = st.text_area("Markdown content",
                                    "## Overview\n\nDescribe the typology, red flags, and procedures…",
                                    height=180)
                if st.form_submit_button("Save & index"):
                    if len(body.strip()) < 40:
                        st.warning("Content too short to index (min ~40 chars).")
                    else:
                        safe = ctx.rag.save_document(title, body)
                        st.success(f"Saved `{safe}.md` and re-indexed.")
                        st.rerun()
        with tab_url:
            url = st.text_input("Page URL", "https://www.fincen.gov/news-room/advisories")
            if st.button("Fetch & index", disabled=not url):
                try:
                    text, page_title = _fetch_page_text(url)
                    safe = ctx.rag.save_document(
                        "web_" + re.sub(r"\W+", "_", page_title or url)[:48],
                        f"# {page_title or url}\n\n> Ingested from {url} "
                        f"(untrusted external source).\n\n{text}")
                    st.success(f"Ingested {len(text):,} chars as `{safe}.md`.")
                    st.rerun()
                except Exception as e:  # network errors, bad HTML, etc.
                    st.error(f"Ingest failed: {e}")
            st.caption("External content is stored verbatim and treated as untrusted evidence.")
        with tab_del:
            for s in stats["sources"]:
                if s == "case_learnings":
                    continue  # learnings are append-only
                if st.button(f"Delete {s}.md", key=f"kb_del_{s}"):
                    ctx.rag.delete_document(s)
                    st.warning(f"Deleted `{s}.md` and re-indexed.")
                    st.rerun()
        panel_end()
    panel("Retrieval Evaluation", "Labeled local queries · ranking quality and lexical evidence-grounding proxy")
    if st.button("Evaluate knowledge base", key="evaluate_rag_quality"):
        with st.spinner("Scoring retrieval against the labeled query set…"):
            st.session_state["rag_quality"] = write_rag_quality(ctx.rag)
    quality = st.session_state.get("rag_quality")
    if quality:
        columns = st.columns(5)
        columns[0].metric("Recall@k", f'{quality["recall_at_k"]:.1%}')
        columns[1].metric("Precision@k", f'{quality["precision_at_k"]:.1%}')
        columns[2].metric("MRR", f'{quality["mrr"]:.2f}')
        columns[3].metric("Hit rate", f'{quality["hit_rate_at_k"]:.1%}')
        columns[4].metric("Claim coverage", f'{quality["reference_claim_coverage"]:.1%}')
        st.caption(quality["faithfulness_method"])
        st.dataframe(pd.DataFrame(quality["results"]), hide_index=True, width="stretch")
    else:
        st.caption("Run the labeled benchmark to generate reports/rag_quality.json.")
    panel_end()
