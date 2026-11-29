
"""Graph Investigation Agent (System B increment): NetworkX fund-flow analysis.

Given flagged transactions, traces account links: pass-through paths, cycles,
and connected components within a time window. Output feeds Risk & Critic.
"""
from __future__ import annotations
from datetime import datetime
import networkx as nx
import pandas as pd
from ..core.state import GraphFinding, TxFlag

class GraphInvestigationAgent:
    name = "Graph Investigation Agent"

    def __init__(self, window_hours: float = 72.0):
        self.window = window_hours

    @staticmethod
    def _ts(s):
        if hasattr(s, "timestamp"):      # pandas Timestamp / datetime
            return float(s.timestamp())
        return datetime.fromisoformat(str(s)).timestamp()

    def investigate(self, flags: list[TxFlag], all_tx: pd.DataFrame) -> list[GraphFinding]:
        if not flags: return []
        ids = {f.tx_id for f in flags}
        sub = all_tx[all_tx["tx_id"].isin(ids)].copy()
        sub["_ts"] = sub["timestamp"].map(self._ts)
        G = nx.DiGraph()
        for _, r in sub.iterrows():
            G.add_edge(r["sender"], r["receiver"], tx=r["tx_id"], ts=r["_ts"],
                       amount=r["amount"])
        findings: list[GraphFinding] = []
        # connected components -> groups of linked suspicious accounts
        for comp in nx.weakly_connected_components(G):
            sg = G.subgraph(comp)
            edges = [d["tx"] for _, _, d in sg.edges(data=True)]
            if len(edges) < 2: continue
            accts = sorted(comp)
            finding = GraphFinding(kind="component", accounts=accts, edges=edges,
                detail=f"{len(accts)} accounts linked by {len(edges)} flagged transfers")
            # longest path heuristic on time-ordered DAG (within window)
            for path in self._time_ordered_paths(sg):
                if len(path) >= 4:
                    finding = GraphFinding(kind="path", accounts=path,
                        edges=self._path_edges(sg, path),
                        detail="rapid onward-transfer chain: " +
                               " -> ".join(path))
                    findings.append(finding)
            # cycles (circular flow)
            try:
                cyc = nx.find_cycle(sg)
                cyc_edges = [sg[u][v]["tx"] for u, v in cyc]
                findings.append(GraphFinding(kind="cycle",
                    accounts=sorted({n for e in cyc for n in e[:2]}),
                    edges=cyc_edges,
                    detail="circular fund flow detected (funds return toward origin)"))
            except nx.NetworkXNoCycle:
                pass
            findings.append(finding)
        return findings

    def _time_ordered_paths(self, G, max_starts=5):
        """Greedy longest time-forward path from highest-out-degree nodes."""
        out = []
        starts = sorted(G.nodes, key=lambda n: -G.out_degree(n))[:max_starts]
        for s in starts:
            path, cur, seen = [s], s, {s}
            while True:
                nxts = [(d["ts"], v) for _, v, d in G.out_edges(cur, data=True)
                        if v not in seen]
                if not nxts: break
                ts_min = min(t for t, _ in nxts)
                cand = [v for t, v in nxts if t - ts_min <= self.window * 3600]
                if not cand: break
                nxt = min(cand, key=lambda v: G[v] and 0 or 1) if cand else None
                nxt = cand[0]
                path.append(nxt); seen.add(nxt); cur = nxt
            if len(path) >= 4: out.append(path)
        return out

    @staticmethod
    def _path_edges(G, path):
        edges = []
        for a, b in zip(path, path[1:]):
            if G.has_edge(a, b):
                edges.append(G[a][b]["tx"])
        return edges
