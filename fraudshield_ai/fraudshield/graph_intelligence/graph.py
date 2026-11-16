"""Prajwal: evidence-linked, time-aware directed multigraph investigation.

A path is an observed sequence of transfers, not a finding of fraud.
"""
from __future__ import annotations
from collections import defaultdict
import pandas as pd
import networkx as nx

REQUIRED = {'tx_id', 'sender', 'receiver', 'amount', 'timestamp'}


def _records(df):
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f'Missing transaction fields: {sorted(missing)}')
    if df.tx_id.isna().any() or df.tx_id.duplicated().any():
        raise ValueError('Transaction IDs must be present and unique')
    d = df.copy()
    d['timestamp'] = pd.to_datetime(d['timestamp'], errors='raise')
    d['amount'] = pd.to_numeric(d['amount'], errors='raise')
    if d[['sender', 'receiver', 'timestamp', 'amount']].isna().any().any() or (d.amount <= 0).any():
        raise ValueError('Invalid transaction record')
    if (d.sender.astype(str) == d.receiver.astype(str)).any():
        raise ValueError('Self transfers are not supported in this prototype')
    return d.sort_values(['timestamp', 'tx_id'])


def build_graph(df):
    """Preserve parallel transfers and transaction IDs (MultiDiGraph)."""
    g = nx.MultiDiGraph()
    for t in _records(df).itertuples(index=False):
        g.add_edge(str(t.sender), str(t.receiver), key=str(t.tx_id),
                   tx_id=str(t.tx_id), amount=float(t.amount),
                   timestamp=pd.Timestamp(t.timestamp).isoformat())
    return g


def _temporal_walks(outgoing, seed, max_hops, max_gap_minutes, limit):
    """Chronologically valid paths; one transfer per hop, bounded search."""
    found = []
    stack = [(seed, [], {seed}, None)]
    while stack and len(found) < limit:
        node, chain, visited, previous = stack.pop()
        if len(chain) >= 2:
            found.append(chain)
            if len(found) >= limit:
                break
        if len(chain) >= max_hops:
            continue
        for edge in reversed(outgoing.get(node, [])):
            ts = edge['time']
            if previous is not None:
                elapsed = (ts - previous).total_seconds() / 60
                if elapsed < 0 or elapsed > max_gap_minutes:
                    continue
            if edge['target'] in visited:
                continue
            stack.append((edge['target'], chain + [edge],
                          visited | {edge['target']}, ts))
    return found


def investigate(df, flagged_ids, max_paths=12, max_hops=5, max_gap_minutes=60,
                max_neighbors=30, max_edges=300, neighborhood_hops=1):
    """Return legacy paths/cycles plus verifiable transaction-level path evidence.

    The seed neighborhood is limited for UI responsiveness. A cycle is a
    directed structural cycle; its transfers need not be time ordered.
    """
    if max_paths < 1 or max_hops < 2 or max_gap_minutes <= 0:
        raise ValueError('Invalid investigation limits')
    d = _records(df)
    g = build_graph(d)
    requested = list(dict.fromkeys(str(x) for x in flagged_ids))
    by_id = d.set_index('tx_id', drop=False)
    matched = [tid for tid in requested if tid in by_id.index]
    seeds = set()
    for tid in matched:
        t = by_id.loc[tid]
        seeds.update((str(t.sender), str(t.receiver)))
    nodes = set(seeds)
    frontier = set(seeds)
    for _ in range(neighborhood_hops):
        next_frontier = set()
        for s in sorted(frontier):
            if s in g:
                next_frontier.update(sorted(g.successors(s))[:max_neighbors])
                next_frontier.update(sorted(g.predecessors(s))[:max_neighbors])
        next_frontier -= nodes
        nodes.update(next_frontier)
        frontier = next_frontier
    sub = g.subgraph(nodes).copy()
    all_edges = sorted(sub.edges(keys=True, data=True), key=lambda x: (x[3]['timestamp'], x[2]))
    # Keep all graph analysis edges; limit only the rendered edge list.
    outgoing = defaultdict(list)
    for u, v, k, attr in all_edges:
        outgoing[u].append({'source': u, 'target': v, 'tx_id': k,
                            'amount': attr['amount'], 'timestamp': attr['timestamp'],
                            'time': pd.Timestamp(attr['timestamp'])})
    temporal = []
    seen = set()
    for s in sorted(seeds):
        for chain in _temporal_walks(outgoing, s, max_hops, max_gap_minutes, max_paths):
            ids = tuple(e['tx_id'] for e in chain)
            if ids in seen:
                continue
            seen.add(ids)
            temporal.append({
                'accounts': [chain[0]['source']] + [e['target'] for e in chain],
                'tx_ids': list(ids),
                'amounts': [e['amount'] for e in chain],
                'timestamps': [e['timestamp'] for e in chain],
                'duration_minutes': round((chain[-1]['time'] - chain[0]['time']).total_seconds() / 60, 3),
            })
            if len(temporal) >= max_paths:
                break
        if len(temporal) >= max_paths:
            break
    simple = nx.DiGraph(sub)
    cycles = []
    for cycle in nx.simple_cycles(simple, length_bound=min(max_hops, 6)):
        cycles.append(cycle)
        if len(cycles) >= max_paths:
            break
    rendered = [{'source': u, 'target': v, 'tx_id': k,
                 'amount': a['amount'], 'timestamp': a['timestamp'],
                 'flagged': k in matched} for u, v, k, a in all_edges[:max_edges]]
    return {
        'nodes': sorted(sub.nodes)[:300], 'edges': rendered,
        'paths': [p['accounts'] for p in temporal], 'cycles': cycles,
        'temporal_paths': temporal, 'flagged_ids': matched,
        'unmatched_flagged_ids': [tid for tid in requested if tid not in matched],
        'graph_stats': {'all_accounts': g.number_of_nodes(),
                        'all_transactions': g.number_of_edges(),
                        'subgraph_accounts': sub.number_of_nodes(),
                        'subgraph_transactions': sub.number_of_edges()},
        'limitations': ['Structural cycles do not prove circular laundering.',
                        'Time-aware paths are candidate flows, not proof the same funds moved.',
                        'Seed-neighborhood and path limits may omit other relationships.'],
    }
