
"""Reusable dashboard components: KPI cards, chips, panels, screen headers."""
from __future__ import annotations

import streamlit as st

from ..core.formatting import format_inr, format_inr_compact
from .theme import ACCENTS

section = "Home"  # set by the navigation layer before rendering a screen

def kpi(title, value, delta, color="blue"):
    st.markdown(f'<div class="kpi" style="--ac:{ACCENTS[color]}">'
                f'<div class="t">{title}</div><div class="v">{value}</div>'
                f'<div class="d">{delta}</div></div>', unsafe_allow_html=True)

def chip(txt, kind): return f'<span class="chip badge-{kind}">{txt}</span>'

def inr_amount(amount, decimals=0):
    """Rupees with Indian digit grouping (Memory.md D-11), e.g. ₹12,34,567."""
    return format_inr(amount, decimals)


def inr_compact(amount):
    """Short rupees for KPI tiles, e.g. ₹1.25 Cr / ₹4.30 L."""
    return format_inr_compact(amount)

def panel(title, sub=""):
    st.markdown(f'<div class="panel"><h3>{title}</h3>'
                + (f'<div class="sub">{sub}</div>' if sub else "")
                + '<div style="height:6px"></div>', unsafe_allow_html=True)

def panel_end(): st.markdown('</div>', unsafe_allow_html=True)

def screen_header(title, description):
    st.markdown(f'<div class="page-eyebrow">{section.upper()} / INVESTIGATION WORKSPACE</div>',
                unsafe_allow_html=True)
    st.title(title)
    st.caption(description)
