"""FraudShield AI — Milestone 6.1 visual investigation dashboard.
Run from project root: python -m streamlit run fraudshield/dashboard/app.py
Presentation only: never changes ML predictions, evidence or risk decisions.
"""
from __future__ import annotations

from html import escape
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from fraudshield.dashboard.analytics import portfolio_metrics, filter_cases, chronological_transfers, comparison_frame
from fraudshield.dashboard.data import (
    load_summary, load_case, outcome_table, directed_graph, report_json, catalog_frame,
)


def readable(value):
    """Safely convert values into readable dashboard text."""

    import numpy as np
    import pandas as pd

    if value is None:
        return "Not recorded"

    if isinstance(value, np.ndarray):
        if value.size == 0:
            return "Not recorded"
        return ", ".join(str(x) for x in value.flatten())

    if isinstance(value, (list, tuple, set)):
        if len(value) == 0:
            return "Not recorded"
        return ", ".join(str(x) for x in value)

    if isinstance(value, dict):
        if len(value) == 0:
            return "Not recorded"
        return ", ".join(f"{k}: {v}" for k, v in value.items())

    if isinstance(value, str):
        return value if value.strip() else "Not recorded"

    try:
        if pd.isna(value):
            return "Not recorded"
    except (TypeError, ValueError):
        pass

    return str(value)


def render_evidence(title, value):
    """Render arbitrary existing report structures without showing raw JSON."""
    st.markdown(f'#### {title}')
    if value is None or value == '' or value == [] or value == {}:
        st.caption('No entries recorded for this case.')
    elif isinstance(value, dict):
        scalar = {k: readable(v) for k, v in value.items() if not isinstance(v, (dict, list))}
        if scalar:
            st.dataframe(pd.DataFrame([{'Field': k.replace('_', ' ').title(), 'Finding': v}
                                       for k, v in scalar.items()]), hide_index=True, use_container_width=True)
        for k, v in value.items():
            if isinstance(v, (dict, list)):
                render_evidence(k.replace('_', ' ').title(), v)
    elif isinstance(value, list):
        if all(isinstance(v, dict) for v in value):
            rows = [{str(k).replace('_', ' ').title(): readable(v) for k, v in item.items()}
                    for item in value]
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        else:
            st.dataframe(pd.DataFrame({'Finding': [readable(v) for v in value]}),
                         hide_index=True, use_container_width=True)
    else:
        st.write(readable(value))


def html_case_report(case_id, description, tx, report, row):
    """Self-contained, printable HTML report; all source strings escaped."""
    def table_rows(items):
        return ''.join('<tr>' + ''.join(f'<td>{escape(readable(v))}</td>' for v in item) + '</tr>'
                       for item in items)
    transaction_rows = table_rows([
        (r.tx_id, r.timestamp, r.sender, r.receiver, f'${float(r.amount):,.2f}')
        for r in tx.sort_values('timestamp').itertuples(index=False)
    ])
    sections = [
        ('Detection diagnostics', report.get('detection_diagnostics', {})),
        ('Guidance references', report.get('guidance_source_ids', [])),
        ('Evidence review', report.get('evidence_review', {})),
        ('Risk assessment', report.get('risk', {})),
        ('Independent critic', report.get('critic', {})),
    ]
    section_html = ''.join(
        f'<h2>{escape(name)}</h2><pre>{escape(json.dumps(value, indent=2, ensure_ascii=False, default=str))}</pre>'
        for name, value in sections
    )
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>FraudShield — {escape(case_id)}</title><style>
body{{font-family:Arial,sans-serif;color:#17233b;max-width:1100px;margin:36px auto;padding:0 20px}}
h1{{color:#12365b}}h2{{margin-top:32px;border-bottom:2px solid #dbeafe;padding-bottom:7px}}
.notice{{background:#eff6ff;padding:14px;border-radius:8px}}table{{border-collapse:collapse;width:100%}}
th,td{{border-bottom:1px solid #e2e8f0;text-align:left;padding:9px;font-size:13px}}
th{{background:#f1f5f9}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f8fafc;padding:14px}}
@media print{{body{{margin:0}}}}</style></head><body>
<h1>FraudShield AI — Investigation Report</h1>
<p class="notice">Academic synthetic data only. Alerts and heuristic risk scores are not fraud findings. Human review required.</p>
<h2>Case summary</h2><table><tbody>
{table_rows([('Case ID',case_id),('Description',description),('Enhanced alert',bool(row.model_flagged)),
('Priority',row.priority),('Risk score',row.risk_score),('Transaction count',len(tx)),
('Observed volume (USD)',f'${tx.amount.sum():,.2f}'),
('Recommendation',report.get('recommendation','Human investigation required.'))])}
</tbody></table><h2>Chronological transactions</h2>
<table><thead><tr><th>Transaction</th><th>Timestamp</th><th>Sender</th><th>Receiver</th><th>Amount</th></tr></thead>
<tbody>{transaction_rows}</tbody></table>{section_html}
<p><small>Generated from existing Milestone 5.1 outputs. No independent reclassification.</small></p>
</body></html>'''


def coloured_bar(labels, values, palette, height=280):
    """Presentation-only chart; original data values are unchanged."""
    fig = go.Figure(go.Bar(x=labels, y=values,
        marker=dict(color=[palette[i % len(palette)] for i in range(len(labels))],
                    line=dict(color='#e7d8c6', width=.6)),
        hovertemplate='%{x}: %{y:,.2f}<extra></extra>'))
    fig.update_layout(height=height, margin=dict(l=8,r=8,t=15,b=40),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='#302e32',
        font=dict(color='#f0e5d9'), xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor='#514b4c', zeroline=False), showlegend=False)
    return fig


st.set_page_config(page_title='FraudShield AI | Investigations', page_icon='🛡️', layout='wide')
st.markdown('''<style>
/* M6.3 — multi-neutral editorial palette, distinct section identities */
:root {--canvas:#18191d;--ink:#f6f2ec;--muted:#c2bdb6;--line:#55515a;}
.stApp {background:linear-gradient(135deg,#1a1b20 0%,#262226 45%,#1e2524 100%);color:var(--ink)}
.block-container {padding-top:4.9rem;max-width:1500px;padding-bottom:3rem}
[data-testid="stSidebar"] {background:linear-gradient(165deg,#302c30,#252b2a 65%,#332d2c);border-right:1px solid #645b59}
[data-testid="stSidebar"] * {color:#f0e9df}
h1,h2,h3 {color:#fff5eb!important;letter-spacing:-.02em}
p,label {color:#e0d8ce}
[data-testid="stCaptionContainer"] {color:#c5beb5}
.fs-hero {margin-top:.7rem;background:linear-gradient(115deg,#40352f,#38323c 49%,#293a36);border:1px solid #806a5a;border-left:5px solid #e8b77d;border-radius:17px;padding:23px 26px;margin-bottom:18px;box-shadow:0 12px 28px #0003}
.fs-eyebrow {color:#f1c88d;letter-spacing:.15em;font-size:.76rem;font-weight:800}
.fs-hero h1 {margin:.25rem 0 .4rem;font-size:2.05rem}
.fs-subtitle {color:#e2d5c9;font-size:.94rem}
.fs-chip {display:inline-block;margin-top:10px;border-radius:50px;background:#425044;color:#d0f0b6;border:1px solid #85986c;font-size:.76rem;padding:5px 12px;font-weight:750}
.fs-sidebrand {background:linear-gradient(125deg,#55403e,#3e4842);border:1px solid #8d736b;border-radius:15px;padding:16px;margin-bottom:16px}
.fs-sidebrand strong {color:#ffda9d;font-size:1.13rem;letter-spacing:.04em}
.fs-sidebrand small {color:#e5d5c4}
.fs-note {background:#353b34;border:1px solid #66745b;border-radius:12px;padding:12px 16px;margin:8px 0 20px;color:#e0e9d5;font-size:.84rem}
[data-testid="stMetric"] {background:linear-gradient(145deg,#433a3d,#332f34);border:1px solid #78676c;border-radius:16px;padding:18px;box-shadow:0 7px 20px #0002;min-height:117px}
[data-testid="stMetricLabel"] {color:#e2d5cd;font-weight:700;letter-spacing:.04em}
[data-testid="stMetricValue"] {color:#f0c99c;font-weight:800}
/* Independent card colours: terracotta, sage, gold, lavender, and mineral */
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+1) [data-testid="stMetric"] {background:linear-gradient(140deg,#563a37,#403034);border-color:#a76d62}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+1) [data-testid="stMetricValue"] {color:#ffad95}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+2) [data-testid="stMetric"] {background:linear-gradient(140deg,#394a3f,#2d3b35);border-color:#6f9879}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+2) [data-testid="stMetricValue"] {color:#b8e1a9}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+3) [data-testid="stMetric"] {background:linear-gradient(140deg,#514535,#3d362d);border-color:#a58b5b}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+3) [data-testid="stMetricValue"] {color:#ffd28b}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+4) [data-testid="stMetric"] {background:linear-gradient(140deg,#484052,#352f3e);border-color:#9280a3}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+4) [data-testid="stMetricValue"] {color:#d7b9f6}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+5) [data-testid="stMetric"] {background:linear-gradient(140deg,#35464a,#2d383c);border-color:#719399}
[data-testid="stHorizontalBlock"] [data-testid="column"]:nth-child(5n+5) [data-testid="stMetricValue"] {color:#a3e1dd}
.stTabs [data-baseweb="tab-list"] {gap:6px;flex-wrap:wrap;border-bottom:1px solid #756b65}
.stTabs [data-baseweb="tab"] {background:#383439;border:1px solid #665b60;border-radius:10px 10px 0 0;padding:10px 13px;color:#e2d9d1;font-weight:650}
.stTabs [aria-selected="true"] {background:#76503f!important;color:#fff7e8!important;border-color:#e1aa77!important}
[data-testid="stDataFrame"],[data-testid="stPlotlyChart"] {border:1px solid #665e5d;border-radius:12px;overflow:hidden}
[data-testid="stExpander"] {background:#343239;border:1px solid #766b72;border-radius:12px}
[data-testid="stAlert"] {border-radius:12px}
div.stButton>button,div.stDownloadButton>button {background:#56483f;color:#fff4e7;border:1px solid #b79a78;border-radius:10px;font-weight:650}
div.stButton>button:hover,div.stDownloadButton>button:hover {background:#77614e;color:#fff;border-color:#edc38d}
@media(max-width:700px){.fs-hero h1{font-size:1.55rem}}
</style>''', unsafe_allow_html=True)
st.markdown('''<section class="fs-hero">
  <div class="fs-eyebrow">FRAUDSHIELD / FINANCIAL INTELLIGENCE</div>
  <h1>🛡️ FraudShield AI</h1>
  <div class="fs-subtitle">Explainable multi-agent financial crime investigations · IIT Roorkee capstone</div>
  <span class="fs-chip">● SYNTHETIC DEMO + USER UPLOAD INVESTIGATION</span>
</section>''', unsafe_allow_html=True)
st.markdown('''<div class="fs-note">ⓘ Academic prototype. The legacy examples are synthetic. Uploaded transactions are analyzed separately; no automated fraud findings or account blocking. Human review required.</div>''',
unsafe_allow_html=True)
mode = st.radio('Workspace', ['Synthetic demonstration (M6.3)', 'Upload & live investigation (M7)'],
                horizontal=True, key='fraudshield_workspace')
if mode.startswith('Upload'):
    from fraudshield.dashboard.upload_ui import show
    show()
    st.stop()

try:
    summary = outcome_table(load_summary())
except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.code('python -m fraudshield.fraud_ml.run\npython -m fraudshield.orchestration.run', language='powershell')
    st.stop()

catalog = catalog_frame()
summary = summary.merge(catalog[['case_id', 'description']], on='case_id', how='left')
with st.sidebar:
    st.markdown('''<div class="fs-sidebrand"><strong>◈ FRAUDSHIELD</strong><br>
    <small>FINANCIAL INTELLIGENCE · M7 / M6.3</small></div>''', unsafe_allow_html=True)
    st.header('Investigation controls')
    selected = st.selectbox('Select scenario', summary.case_id.tolist())
    st.caption('Synthetic ground-truth labels are shown only for evaluation, not used as model inputs.')
    st.markdown('**Pipeline**')
    st.caption('Isolation Forest → Behavioral Detection → NetworkX → RAG → Risk/Critic → Report')
try:
    tx, report = load_case(selected)
except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.stop()
case_row = summary.loc[summary.case_id.eq(selected)].iloc[0]
flagged = report.get('flagged_transaction_ids', []) or []
tabs = st.tabs(['Overview', 'Case investigation', 'Graph network', 'RAG & evidence', 'Risk & critic', 'Reports', 'Case comparison'])

with tabs[0]:
    st.subheader('Investigation portfolio')
    stats = portfolio_metrics(summary)
    a, b, c, d, e = st.columns(5)
    a.metric('Cases', stats['cases'])
    b.metric('Enhanced alerts', stats['alerts'])
    c.metric('Precision (case-level)', f"{stats['precision']:.1%}" if stats['precision'] is not None else 'N/A')
    d.metric('Recall (case-level)', f"{stats['recall']:.1%}" if stats['recall'] is not None else 'N/A')
    e.metric('F1 (case-level)', f"{stats['f1']:.1%}" if stats['f1'] is not None else 'N/A')
    st.caption('These are case-level synthetic evaluation metrics, not the held-out transaction-level ML metrics.')
    left, right = st.columns(2)
    with left:
        st.markdown('**Synthetic evaluation outcomes**')
        counts = summary.evaluation_outcome.value_counts().reindex(['TP', 'FP', 'TN', 'FN'], fill_value=0)
        st.plotly_chart(coloured_bar(counts.index.tolist(), counts.values.tolist(), ['#b2d6ac','#d89c86','#9bb2bc','#bfa2d1']), use_container_width=True)
    with right:
        st.markdown('**Investigation priorities**')
        counts = summary.priority.value_counts().reindex(['High', 'Medium', 'Low'], fill_value=0)
        st.plotly_chart(coloured_bar(counts.index.tolist(), counts.values.tolist(), ['#df907c','#e9c17c','#9ab5a0']), use_container_width=True)
    st.markdown('#### Confusion matrix — synthetic cases')
    matrix = [[stats['tn'], stats['fp']], [stats['fn'], stats['tp']]]
    fig_cm = go.Figure(go.Heatmap(z=matrix, x=['Predicted negative', 'Predicted positive'],
        y=['Actually negative', 'Actually positive'], text=matrix, texttemplate='%{text}',
        colorscale=[[0,'#38343b'],[0.5,'#a27968'],[1,'#e7c486']], showscale=False))
    fig_cm.update_layout(height=290, margin=dict(l=10,r=10,t=15,b=15),
                         paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                         font=dict(color='#f2e9df'))
    st.plotly_chart(fig_cm, use_container_width=True)
    st.markdown('#### Case register')
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        chosen_priorities = st.multiselect('Priority', sorted(summary.priority.dropna().unique()), key='portfolio_priority')
    with fc2:
        chosen_outcomes = st.multiselect('Evaluation outcome', ['TP','FP','TN','FN'], key='portfolio_outcome')
    with fc3:
        chosen_patterns = st.multiselect('Pattern', sorted(summary.pattern.dropna().unique()), key='portfolio_pattern')
    search_text = st.text_input('Search case ID or description', key='portfolio_search')
    filtered_summary = filter_cases(summary, chosen_priorities, chosen_outcomes, chosen_patterns, search_text)
    st.caption(f'Showing {len(filtered_summary)} of {len(summary)} cases')
    cols = [c for c in ['case_id','pattern','description','model_flagged','priority','risk_score',
                        'evaluation_outcome','behavioral_patterns'] if c in summary.columns]
    st.dataframe(filtered_summary[cols], use_container_width=True, hide_index=True)
    st.download_button('Download case register (CSV)', filtered_summary.to_csv(index=False).encode('utf-8'),
                       file_name='fraudshield_case_summary.csv', mime='text/csv')

with tabs[1]:
    st.subheader(f'{selected} — {readable(case_row.description)}')
    a, b, c, d = st.columns(4)
    a.metric('Transactions', len(tx))
    b.metric('Observed volume', f'${tx.amount.sum():,.2f}')
    c.metric('Enhanced alert', 'Yes' if bool(case_row.model_flagged) else 'No')
    d.metric('Priority', str(case_row.priority))
    st.markdown('#### Detection comparison')
    comparison = pd.DataFrame([
        {'Detector': 'Raw Isolation Forest', 'Alert': readable(case_row.get('raw_ml_flagged', 'Not recorded'))},
        {'Detector': 'Integrated behavioral + ML', 'Alert': readable(bool(case_row.model_flagged))},
        {'Detector': 'Behavioral patterns', 'Alert': readable(case_row.get('behavioral_patterns', 'Not recorded'))},
    ])
    st.dataframe(comparison, use_container_width=True, hide_index=True)
    with st.expander('Behavioral detector diagnostics'):
        render_evidence('Recorded diagnostics', report.get('detection_diagnostics', {}))
    st.markdown('#### Transaction timeline')
    display_tx = tx[['tx_id', 'timestamp', 'sender', 'receiver', 'amount']].sort_values('timestamp')
    st.dataframe(display_tx, use_container_width=True, hide_index=True,
                 column_config={'amount': st.column_config.NumberColumn('Amount (USD)', format='$%.2f')})
    st.markdown('#### Chronological transfer timeline')
    timeline = chronological_transfers(tx)
    timeline['direction'] = timeline['sender'].astype(str) + ' → ' + timeline['receiver'].astype(str)
    timeline['flagged'] = timeline['tx_id'].astype(str).isin(set(map(str, flagged)))
    fig_t = go.Figure()
    for marked, color, label in [(False, '#b4b8a4', 'Other transfers'), (True, '#ff8e7b', 'Flagged transfers')]:
        subset = timeline[timeline.flagged.eq(marked)]
        if not subset.empty:
            fig_t.add_trace(go.Scatter(x=subset.timestamp, y=subset.amount, mode='lines+markers',
                name=label, marker=dict(color=color, size=11),
                customdata=subset[['tx_id','direction']].to_numpy(),
                hovertemplate='%{customdata[0]}<br>%{customdata[1]}<br>$%{y:,.2f}<extra></extra>'))
    fig_t.update_layout(xaxis_title='Transaction timestamp', yaxis_title='Amount (USD)',
                        height=340, margin=dict(l=15,r=15,t=15,b=30), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='#302e32', font=dict(color='#efe6dc'))
    st.plotly_chart(fig_t, use_container_width=True)
    st.markdown('#### Transfer amount by transaction')
    st.plotly_chart(coloured_bar(display_tx['tx_id'].astype(str).tolist(), display_tx['amount'].tolist(), ['#e2aa80','#a9c2aa','#b9a2cf','#9abbbd','#e5c783'], height=350), use_container_width=True)

with tabs[2]:
    st.subheader(f'Directed account transfers — {selected}')
    st.caption('Arrows represent actual sender → receiver transfers. Red highlights workflow-flagged transactions.')
    show_only = st.checkbox('Show only flagged transactions', value=False)
    graph_tx = tx.loc[tx.tx_id.astype(str).isin(set(map(str, flagged)))] if show_only else tx
    if graph_tx.empty:
        st.warning('No flagged transactions in this case. Disable the filter to view all transfers.')
    else:
        st.plotly_chart(directed_graph(graph_tx, flagged), use_container_width=True)
    a, b, c = st.columns(3)
    a.metric('Flagged transactions', len(flagged))
    b.metric('Candidate temporal paths', report.get('graph_temporal_paths', 0))
    c.metric('Structural cycles', report.get('structural_cycles', 0))
    st.caption('Candidate paths and cycles are investigation leads, not proof of fraud.')

with tabs[3]:
    st.subheader('Retrieved guidance & evidence provenance')
    st.caption('Guidance documents supply context; they do not establish that a transfer is fraudulent.')
    render_evidence('Guidance source IDs', report.get('guidance_source_ids', []))
    ev = report.get('evidence_review', {}) or {}
    render_evidence('Verified guidance references', ev.get('verified_guidance', []))
    render_evidence('Validated chronological paths', ev.get('validated_temporal_paths', []))
    render_evidence('Rejected paths', ev.get('rejected_temporal_paths', []))

with tabs[4]:
    st.subheader('Risk assessment & independent critic')
    risk = report.get('risk', {}) or {}
    critic = report.get('critic', {}) or {}
    a, b, c = st.columns(3)
    score = risk.get('score')
    a.metric('Heuristic priority score', f'{score}/100' if score is not None else 'Not available')
    b.metric('Priority', readable(risk.get('priority')))
    approved = critic.get('approved')
    c.metric('Critic check', 'Passed' if approved is True else 'Needs review' if approved is False else 'Not recorded')
    if isinstance(score, (int, float)) and 0 <= score <= 100:
        gauge = go.Figure(go.Indicator(mode='gauge+number', value=score,
                                     gauge={'axis': {'range': [0, 100]},
                                            'bar': {'color': '#d99b72'}}))
        gauge.update_layout(height=245, margin=dict(l=30,r=30,t=25,b=15), paper_bgcolor='rgba(0,0,0,0)', font=dict(color='#f3e6d7'))
        st.plotly_chart(gauge, use_container_width=True)
    st.warning('Heuristic score is not a calibrated probability of fraud. Human investigation remains required.')
    render_evidence('Risk indicators', risk.get('indicators', []))
    render_evidence('Critic issues', critic.get('issues', []))
    render_evidence('Known uncertainties', critic.get('uncertainties', []))
    st.markdown('#### Recommendation')
    st.write(readable(report.get('recommendation', 'Human investigation required.')))

with tabs[5]:
    st.subheader(f'Investigation report — {selected}')
    st.caption('Formatted from the existing orchestration output. No detection or scoring is performed here.')
    st.markdown('#### Executive summary')
    overview = pd.DataFrame([
        ('Case ID', selected), ('Description', case_row.description),
        ('Enhanced alert', readable(bool(case_row.model_flagged))),
        ('Priority', case_row.priority), ('Heuristic risk score', case_row.risk_score),
        ('Transactions', len(tx)), ('Observed volume (USD)', f'${tx.amount.sum():,.2f}'),
        ('Temporal paths', report.get('graph_temporal_paths', 0)),
        ('Structural cycles', report.get('structural_cycles', 0)),
    ], columns=['Item', 'Result'])
    st.dataframe(overview, use_container_width=True, hide_index=True)
    st.markdown('#### Investigation findings')
    render_evidence('Risk indicators', (report.get('risk', {}) or {}).get('indicators', []))
    render_evidence('Evidence review', report.get('evidence_review', {}))
    render_evidence('Independent critic', report.get('critic', {}))
    st.markdown('#### Recommended action')
    st.write(readable(report.get('recommendation', 'Human investigation required.')))
    st.markdown('#### Evidence transactions')
    st.dataframe(tx[['tx_id','timestamp','sender','receiver','amount']].sort_values('timestamp'),
                 use_container_width=True, hide_index=True)
    html = html_case_report(selected, readable(case_row.description), tx, report, case_row)
    col1, col2, col3 = st.columns(3)
    col1.download_button('Download formatted report (HTML)', html.encode('utf-8'),
                         file_name=f'{selected}_investigation.html', mime='text/html')
    col2.download_button('Download transactions (CSV)', tx.to_csv(index=False).encode('utf-8'),
                         file_name=f'{selected}_transactions.csv', mime='text/csv')
    col3.download_button('Download technical JSON', report_json(report).encode('utf-8'),
                         file_name=f'{selected}_investigation.json', mime='application/json')
    st.caption('To create a PDF, open the downloaded HTML in your browser and choose Print → Save as PDF.')

with tabs[6]:
    st.subheader('Compare synthetic investigation cases')
    st.caption('Compare recorded outcomes; this view does not rerun detection or change model decisions.')
    chosen = st.multiselect('Choose 2–5 cases', summary.case_id.tolist(),
                            default=summary.case_id.tolist()[:2], max_selections=5)
    if len(chosen) < 2:
        st.info('Select at least two cases to compare.')
    else:
        compared = comparison_frame(summary, chosen)
        st.dataframe(compared, use_container_width=True, hide_index=True)
        chart_df = compared[['case_id','risk_score']].dropna().set_index('case_id')
        if not chart_df.empty:
            st.plotly_chart(coloured_bar(chart_df.index.astype(str).tolist(), chart_df['risk_score'].tolist(), ['#d68c7d','#9ec7ac','#c5a4d6','#e7c482','#9fbfc6']), use_container_width=True)
        st.download_button('Download comparison CSV', compared.to_csv(index=False).encode('utf-8'),
                           file_name='fraudshield_case_comparison.csv', mime='text/csv')
    st.caption('Expected suspicious is synthetic ground truth; flagged is the recorded system decision.')
