"""Focused, evidence-linked investigation views for the integrated ML→Graph pipeline."""
from __future__ import annotations
from html import escape
from pathlib import Path
import json
import re
import networkx as nx
import plotly.graph_objects as go
from .graph import investigate


def focused_evidence(result: dict, seed_id: str, context_edges: int = 12) -> dict:
    """Show a seed transfer and its evidenced temporal paths, not the whole neighborhood.

    Context edges touch a path account; these are visually separate from evidence.
    """
    paths = [p for p in result['temporal_paths'] if seed_id in p['tx_ids']]
    path_ids = {tid for p in paths for tid in p['tx_ids']}
    path_accounts = {a for p in paths for a in p['accounts']}
    seed = next((e for e in result['edges'] if e['tx_id'] == seed_id), None)
    if seed:
        path_ids.add(seed_id)
        path_accounts.update((seed['source'], seed['target']))
    selected = [e for e in result['edges'] if e['tx_id'] in path_ids]
    context = [e for e in result['edges'] if e['tx_id'] not in path_ids and
               (e['source'] in path_accounts or e['target'] in path_accounts)][:context_edges]
    edges = selected + context
    nodes = sorted({v for e in edges for v in (e['source'], e['target'])})
    return {'nodes': nodes, 'edges': edges, 'seed_id': seed_id,
            'path_ids': sorted(path_ids), 'temporal_paths': paths,
            'context_edge_count': len(context), 'limitations': result.get('limitations', [])}


def investigation_summary(focus: dict) -> dict:
    """Summarize observed transfers without equating summed volume to funds laundered."""
    evidence = [e for e in focus['edges'] if e['tx_id'] in set(focus['path_ids'])]
    ordered = sorted(evidence, key=lambda e: (e['timestamp'], e['tx_id']))
    from datetime import datetime
    timestamps = [datetime.fromisoformat(str(e['timestamp'])) for e in ordered]
    duration = round((max(timestamps) - min(timestamps)).total_seconds() / 60, 2) if timestamps else 0
    return {
        'seed_transaction': focus['seed_id'],
        'evidence_transactions': len(evidence),
        'evidence_accounts': len({a for e in evidence for a in (e['source'], e['target'])}),
        'candidate_temporal_paths': len(focus['temporal_paths']),
        'observed_transfer_volume': round(sum(float(e['amount']) for e in evidence), 2),
        'first_transfer': ordered[0]['timestamp'] if ordered else None,
        'last_transfer': ordered[-1]['timestamp'] if ordered else None,
        'observation_window_minutes': duration,
        'context_transactions': focus['context_edge_count'],
        'warning': 'Transfer volume counts each observed transfer, not distinct funds. Candidate paths are not proof of fraud.'
    }


def make_focused_figure(focus: dict) -> go.Figure:
    """Directed evidence arrows, chronological labels, and togglable context traces."""
    edges = focus['edges']
    fig = go.Figure()
    if not edges:
        fig.update_layout(title='No matching transaction evidence', template='plotly_white')
        return fig
    graph = nx.Graph()
    for e in edges:
        graph.add_edge(e['source'], e['target'])
    pos = nx.spring_layout(graph, seed=42, k=1.5)
    path_ids = set(focus['path_ids'])
    evidence = sorted((e for e in edges if e['tx_id'] in path_ids),
                      key=lambda e: (e['timestamp'], e['tx_id']))
    context = [e for e in edges if e['tx_id'] not in path_ids]
    important = {v for e in evidence for v in (e['source'], e['target'])}
    sequence = {e['tx_id']: i for i, e in enumerate(evidence, 1)}
    context_trace_indices = []
    for subset, color, width, name, is_context in [
        (context, '#cbd5e1', 1, 'Context transfers', True),
        (evidence, '#dc2626', 3, 'Evidence transfers', False)
    ]:
        xs, ys = [], []
        for e in subset:
            a, b = pos[e['source']], pos[e['target']]
            xs.extend([a[0], b[0], None]); ys.extend([a[1], b[1], None])
        if xs:
            if is_context:
                context_trace_indices.append(len(fig.data))
            fig.add_trace(go.Scatter(x=xs, y=ys, mode='lines',
                                     line={'color': color, 'width': width},
                                     hoverinfo='skip', name=name))
    for subset, color, name, is_context in [
        (context, '#94a3b8', 'Context transactions', True),
        (evidence, '#dc2626', 'Evidence transactions', False)
    ]:
        if not subset:
            continue
        if is_context:
            context_trace_indices.append(len(fig.data))
        fig.add_trace(go.Scatter(
            x=[(pos[e['source']][0] + pos[e['target']][0]) / 2 for e in subset],
            y=[(pos[e['source']][1] + pos[e['target']][1]) / 2 for e in subset],
            mode='markers+text' if not is_context else 'markers',
            text=[str(sequence[e['tx_id']]) for e in subset] if not is_context else None,
            textposition='top center',
            marker={'size': 12 if not is_context else 6, 'color': color},
            customdata=[[e['tx_id'], e['source'], e['target'], e['amount'], e['timestamp']] for e in subset],
            hovertemplate='ID: %{customdata[0]}<br>%{customdata[1]} → %{customdata[2]}<br>Amount: $%{customdata[3]:,.2f}<br>Time: %{customdata[4]}<extra></extra>',
            name=name))
    nodes = list(graph.nodes)
    fig.add_trace(go.Scatter(x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes],
                             mode='markers+text', text=[n if n in important else '' for n in nodes],
                             textposition='top center', hovertext=nodes,
                             hovertemplate='Account %{hovertext}<extra></extra>',
                             marker={'size': [19 if n in important else 10 for n in nodes],
                                     'color': ['#2563eb' if n in important else '#cbd5e1' for n in nodes]},
                             name='Accounts'))
    # Arrowheads are placed near receivers; offset avoids covering account markers.
    annotations = []
    for e in evidence:
        a, b = pos[e['source']], pos[e['target']]
        x = float(a[0] + .83 * (b[0] - a[0]))
        y = float(a[1] + .83 * (b[1] - a[1]))
        tail_x = float(a[0] + .66 * (b[0] - a[0]))
        tail_y = float(a[1] + .66 * (b[1] - a[1]))
        annotations.append(dict(x=x, y=y, ax=tail_x, ay=tail_y, xref='x', yref='y',
                                axref='x', ayref='y', showarrow=True, arrowhead=3,
                                arrowsize=1.5, arrowwidth=2.5, arrowcolor='#b91c1c', text=''))
    buttons = []
    if context_trace_indices:
        buttons = [dict(type='buttons', direction='right', x=0, y=1.13,
                        xanchor='left', yanchor='top', showactive=True,
                        buttons=[
                            dict(label='Show context', method='restyle',
                                 args=[{'visible': True}, context_trace_indices]),
                            dict(label='Hide context', method='restyle',
                                 args=[{'visible': False}, context_trace_indices])])]
    fig.update_layout(title=f"Focused investigation — {focus['seed_id']}", template='plotly_white',
                      height=640, xaxis={'visible': False}, yaxis={'visible': False},
                      annotations=annotations, updatemenus=buttons,
                      legend={'orientation': 'h', 'y': -0.05},
                      margin={'l': 25, 'r': 25, 't': 90, 'b': 60})
    return fig


def _case_html(focus: dict) -> str:
    summary = investigation_summary(focus)
    cards = [('Evidence transfers', summary['evidence_transactions']),
             ('Accounts involved', summary['evidence_accounts']),
             ('Temporal paths', summary['candidate_temporal_paths']),
             ('Observed volume (USD)', f"${summary['observed_transfer_volume']:,.2f}"),
             ('Time window (minutes)', summary['observation_window_minutes'])]
    cells = ''.join(f'<div class="stat"><small>{escape(str(k))}</small><strong>{escape(str(v))}</strong></div>' for k, v in cards)
    rows = ''.join('<tr><td>{}</td><td>{}</td><td>{}</td><td>${:,.2f}</td><td>{}</td></tr>'.format(
        i, escape(str(e['tx_id'])), escape(str(e['source'])) + ' → ' + escape(str(e['target'])),
        float(e['amount']), escape(str(e['timestamp'])))
        for i, e in enumerate(sorted((e for e in focus['edges'] if e['tx_id'] in set(focus['path_ids'])),
                                     key=lambda e: (e['timestamp'], e['tx_id'])), 1))
    graph_html = make_focused_figure(focus).to_html(full_html=False, include_plotlyjs=True)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Investigation {escape(focus['seed_id'])}</title>
<style>body{{font-family:Arial,sans-serif;color:#0f172a;margin:18px;background:#fff}}.stats{{display:flex;flex-wrap:wrap;gap:12px}}.stat{{border:1px solid #cbd5e1;border-radius:8px;padding:10px 14px;min-width:140px}}small{{display:block;color:#475569;margin-bottom:6px}}strong{{font-size:19px}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #e2e8f0}}th{{background:#f1f5f9}}.note{{color:#475569;font-size:13px}}</style></head><body>
<div class="stats">{cells}</div><p class="note">{escape(summary['warning'])} Sequence numbers follow chronological order across the selected evidence network; branches may not form one continuous flow.</p>
{graph_html}<h3>Evidence transactions (chronological)</h3><table><thead><tr><th>#</th><th>Transaction</th><th>Direction</th><th>Amount</th><th>Timestamp</th></tr></thead><tbody>{rows}</tbody></table></body></html>"""

def export_focused_cases(df, seeds, output_dir: str | Path, max_context_edges: int = 12):
    """Write a navigable index and standalone per-case HTML + JSON evidence files."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    entries = []
    for seed in dict.fromkeys(str(s) for s in seeds):
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', seed):
            raise ValueError('Unsafe transaction ID for HTML filename')
        result = investigate(df, [seed], max_paths=40, max_edges=2000, neighborhood_hops=4)
        focus = focused_evidence(result, seed, context_edges=max_context_edges)
        if seed not in result['flagged_ids']:
            continue
        filename = f'case_{seed}.html'
        (out / filename).write_text(_case_html(focus), encoding='utf-8')
        (out / f'case_{seed}.json').write_text(json.dumps({**focus, 'summary': investigation_summary(focus)}, indent=2), encoding='utf-8')
        entries.append({'seed': seed, 'file': filename, 'paths': len(focus['temporal_paths']),
                        'evidence_transactions': len(focus['path_ids'])})
    options = '\n'.join(f'<option value="{escape(e["file"], quote=True)}">{escape(e["seed"])} — {e["paths"]} temporal paths</option>' for e in entries)
    default = escape(entries[0]['file'], quote=True) if entries else ''
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>FraudShield AI — Investigations</title>
<style>body{{font-family:Arial,sans-serif;margin:24px;background:#f8fafc;color:#0f172a}}header{{display:flex;align-items:center;gap:16px;flex-wrap:wrap}}select{{padding:10px;font-size:15px}}iframe{{width:100%;height:1100px;border:1px solid #cbd5e1;background:white;border-radius:12px}}p{{color:#475569}}</style></head>
<body><header><h2>FraudShield AI — Focused Graph Investigations</h2><label for="case">ML-flagged transaction:</label><select id="case">{options}</select></header>
<p>Red edges = evidence transactions in time-respecting candidate paths. Gray edges = limited context. Hover over transaction markers for ID, amount and timestamp. Candidate patterns are not proof of fraud.</p>
<iframe id="graph" title="Selected investigation" src="{default}"></iframe>
<script>document.getElementById('case').addEventListener('change', function(){{document.getElementById('graph').src=this.value;}});</script></body></html>'''
    (out / 'investigations.html').write_text(html, encoding='utf-8')
    (out / 'case_index.json').write_text(json.dumps(entries, indent=2), encoding='utf-8')
    return entries
