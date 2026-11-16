"""Prajwal: interactive Plotly network, with transaction ID hover evidence."""
import networkx as nx
import plotly.graph_objects as go


def make_figure(result):
    g = nx.DiGraph()
    for n in result['nodes']:
        g.add_node(n)
    for edge in result['edges']:
        g.add_edge(edge['source'], edge['target'])
    if not g.nodes:
        return go.Figure(layout={'title': 'No matched flagged transactions'})
    positions = nx.spring_layout(g, seed=42)
    edge_x, edge_y = [], []
    for u, v in g.edges:
        edge_x += [positions[u][0], positions[v][0], None]
        edge_y += [positions[u][1], positions[v][1], None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode='lines',
                             line={'width': 1, 'color': '#94a3b8'}, hoverinfo='skip', name='Transfers'))
    flagged_accounts = {e[k] for e in result['edges'] if e['flagged'] for k in ('source', 'target')}
    fig.add_trace(go.Scatter(x=[positions[n][0] for n in g.nodes],
                             y=[positions[n][1] for n in g.nodes],
                             text=list(g.nodes), mode='markers+text',
                             textposition='top center',
                             marker={'size': 13, 'color': ['#d97706' if n in flagged_accounts else '#2563eb' for n in g.nodes]},
                             name='Accounts'))
    # Individual transactions are displayed as hoverable midpoints, including parallel edges.
    fig.add_trace(go.Scatter(
        x=[(positions[e['source']][0] + positions[e['target']][0]) / 2 for e in result['edges']],
        y=[(positions[e['source']][1] + positions[e['target']][1]) / 2 for e in result['edges']],
        mode='markers', marker={'size': 8, 'color': ['#dc2626' if e['flagged'] else '#64748b' for e in result['edges']]},
        text=[f"{e['tx_id']} | {e['source']} → {e['target']} | ${e['amount']:,.2f} | {e['timestamp']}" for e in result['edges']],
        hovertemplate='%{text}<extra></extra>', name='Transaction evidence'))
    fig.update_layout(title='FraudShield AI — Account Transfer Network', showlegend=True,
                      xaxis={'visible': False}, yaxis={'visible': False},
                      template='plotly_white', height=650)
    return fig
