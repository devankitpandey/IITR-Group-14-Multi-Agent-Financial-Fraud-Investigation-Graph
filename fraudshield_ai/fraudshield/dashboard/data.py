"""Pure data-access and presentation helpers; no detection or scoring decisions."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
from fraudshield.fraud_ml.scenario_catalog import CATALOG, generate_case

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs' / 'milestone5'


def catalog_frame() -> pd.DataFrame:
    return pd.DataFrame(CATALOG, columns=['case_id', 'pattern', 'expected_suspicious', 'description'])


def load_summary(folder: Path = OUT) -> pd.DataFrame:
    path = Path(folder) / 'case_summary.csv'
    if not path.exists():
        raise FileNotFoundError(f'Missing {path}. Run python -m fraudshield.orchestration.run first.')
    df = pd.read_csv(path)
    required = {'case_id', 'model_flagged', 'priority', 'risk_score', 'expected_suspicious'}
    if missing := required - set(df.columns):
        raise ValueError(f'Summary missing fields: {sorted(missing)}')
    return df


def load_case(case_id: str, folder: Path = OUT):
    if case_id not in {c[0] for c in CATALOG}:
        raise ValueError('Unknown case ID')
    folder = Path(folder)
    report_path = folder / 'reports' / f'{case_id}.json'
    if not report_path.exists():
        raise FileNotFoundError(f'Missing {report_path}. Run orchestration first.')
    report = json.loads(report_path.read_text(encoding='utf-8'))
    csv = folder / 'test_cases' / f'{case_id}.csv'
    tx = pd.read_csv(csv) if csv.exists() else generate_case(case_id)
    return tx, report


def outcome_table(summary: pd.DataFrame) -> pd.DataFrame:
    df = summary.copy()
    for col in ('model_flagged', 'expected_suspicious'):
        df[col] = df[col].astype(str).str.lower().map({'true': True, 'false': False})
    df['evaluation_outcome'] = df.apply(
        lambda r: 'TP' if r.expected_suspicious and r.model_flagged else
        'FN' if r.expected_suspicious else 'FP' if r.model_flagged else 'TN', axis=1)
    return df


def directed_graph(tx: pd.DataFrame, flagged_ids=()):
    """Draw only actual transactions. No inferred flows or invented arrows."""
    import networkx as nx
    import plotly.graph_objects as go
    G = nx.MultiDiGraph()
    for r in tx.itertuples(index=False):
        G.add_edge(str(r.sender), str(r.receiver), tx_id=str(r.tx_id), amount=float(r.amount))
    pos = nx.spring_layout(G, seed=17)
    fig = go.Figure()
    flagged = set(map(str, flagged_ids))
    for r in tx.itertuples(index=False):
        u, v = str(r.sender), str(r.receiver)
        x0,y0 = pos[u]; x1,y1 = pos[v]
        is_flagged = str(r.tx_id) in flagged
        color = '#f28a7b' if is_flagged else '#a9c2ae'
        fig.add_trace(go.Scatter(x=[x0,x1],y=[y0,y1],mode='lines',line=dict(color=color,width=3 if is_flagged else 1.7),
                                 hoverinfo='skip',showlegend=False))
        # Arrow annotation follows actual sender-to-receiver direction.
        fig.add_annotation(x=x0+0.83*(x1-x0),y=y0+0.83*(y1-y0),ax=x0+0.62*(x1-x0),ay=y0+0.62*(y1-y0),
                           xref='x',yref='y',axref='x',ayref='y',showarrow=True,arrowhead=3,
                           arrowwidth=2,arrowcolor=color,text='')
        fig.add_trace(go.Scatter(x=[(x0+x1)/2],y=[(y0+y1)/2],mode='markers',
                                 marker=dict(size=10,color=color),showlegend=False,
                                 customdata=[[str(r.tx_id),u,v,float(r.amount),str(r.timestamp)]],
                                 hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]} → %{customdata[2]}<br>$%{customdata[3]:,.2f}<br>%{customdata[4]}<extra></extra>'))
    fig.add_trace(go.Scatter(x=[pos[n][0] for n in G.nodes],y=[pos[n][1] for n in G.nodes],
                             mode='markers+text',text=list(G.nodes),textposition='top center',
                             marker=dict(size=23,color='#d5b78b',line=dict(color='#fff1da',width=1.5)),
                             textfont=dict(color='#f4faff',size=13),
                             hoverinfo='text',showlegend=False))
    fig.update_layout(height=520,margin=dict(l=20,r=20,t=15,b=15),
                      xaxis=dict(visible=False),yaxis=dict(visible=False),plot_bgcolor='#2e2b30',
                      paper_bgcolor='#2e2b30',font=dict(color='#f5e9d8'),dragmode='pan',
                      hoverlabel=dict(bgcolor='#484047',font=dict(color='#ffffff',size=13)))
    return fig


def report_json(report: dict) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False, default=str)
