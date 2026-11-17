"""Screen 3: 3 · Graph Intelligence."""
from __future__ import annotations

import streamlit as st
import hashlib
import json
import os

import numpy as np
import pandas as pd

from ..components import ACCENTS, kpi, chip, usd_amount, panel, panel_end, screen_header


def render(ctx):
    screen_header("Graph Intelligence", "NetworkX fund-flow analysis · paths, cycles, and linked components")
    from fraudshield.graph_intel import GraphInvestigationAgent
    pick = st.selectbox("Case seed", ctx.case_options() or ["(no flags)"])
    if pick != "(no flags)" and ctx.flagged:
        tx_id = pick.split(" ")[0]
        f = next(x for x in ctx.flagged if x.tx_id == tx_id)
        case_flags = [x for x in ctx.flagged if {x.sender, x.receiver} &
                      {f.sender, f.receiver}]
        gia = GraphInvestigationAgent()
        findings = gia.investigate(case_flags or [f], ctx.scored)
        c1, c2, c3 = st.columns(3)
        paths = [g for g in findings if g.kind == "path"]
        cycs = [g for g in findings if g.kind == "cycle"]
        comps = [g for g in findings if g.kind == "component"]
        with c1: kpi("Pass-through Paths", len(paths), "≥4-account chains", "red")
        with c2: kpi("Cycles", len(cycs), "circular flows", "violet")
        with c3: kpi("Linked Components", len(comps), "account clusters", "blue")
        st.markdown("")
        cL, cR = st.columns([3, 2])
        with cL:
            panel("Account Network", "Flagged transfers (node size = degree)")
            import networkx as nx
            ids = {x.tx_id for x in (case_flags or [f])}
            sub = ctx.scored[ctx.scored.tx_id.isin(ids)]
            G = nx.DiGraph()
            for _, r in sub.iterrows():
                G.add_edge(r.sender, r.receiver, weight=r.amount)
            if len(G):
                try:
                    from pyvis.network import Network
                    net = Network(height="560px", directed=True, bgcolor="#141b2d",
                                  font_color="#e6edf3")
                    deg = dict(G.degree())
                    for n in G.nodes:
                        net.add_node(n, label=n, value=max(deg[n], 1),
                                     color="#4d9fff" if deg[n] < 4 else "#ff4d6d")
                    for a, b, d in G.edges(data=True):
                        net.add_edge(a, b, value=max(d["weight"] / 1000, 1),
                                     title=usd_amount(d["weight"]))
                    os.makedirs("reports", exist_ok=True)
                    net.save_graph("reports/_net.html")
                    with open("reports/_net.html") as fh:
                        st.components.v1.html(fh.read(), height=600)
                except ImportError:
                    import matplotlib.pyplot as plt
                    fig, ax = plt.subplots(figsize=(9, 5), facecolor="#141b2d")
                    pos = nx.spring_layout(G, seed=0)
                    nx.draw(G, pos, ax=ax, with_labels=True, node_color="#ff9f43",
                            arrows=True, font_size=8, font_color="white")
                    ax.set_facecolor("#141b2d")
                    st.pyplot(fig)
            panel_end()
        with cR:
            panel("Graph Findings", "")
            if findings:
                for g in findings:
                    icon = {"path": "🔴", "cycle": "🟣", "component": "🔵"}[g.kind]
                    st.markdown(f"**{icon} {g.kind.upper()}** — {g.detail}")
                    st.caption(f"accounts: {', '.join(g.accounts[:8])}")
            else:
                st.info("No linked structure found for this seed.")
            panel_end()
