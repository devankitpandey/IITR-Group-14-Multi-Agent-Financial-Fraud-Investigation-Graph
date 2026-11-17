"""Run from project root: streamlit run fraudshield/dashboard/app.py"""
from __future__ import annotations
import pandas as pd
import streamlit as st
from fraudshield.dashboard.data import load_summary, load_case, outcome_table, directed_graph, report_json, catalog_frame

st.set_page_config(page_title='FraudShield AI | Investigations',page_icon='🛡️',layout='wide')
st.markdown('''<style>
.block-container {padding-top:1.7rem;max-width:1450px}
[data-testid="stMetric"] {background:#f1f5f9;padding:14px;border-radius:10px;border:1px solid #dbe3ed}
</style>''',unsafe_allow_html=True)
st.title('🛡️ FraudShield AI')
st.caption('Explainable synthetic financial investigations | IIT Roorkee capstone | Human review required')
st.info('Academic synthetic data only. Alerts and triage scores are not fraud findings. No automated account blocking.')
try:
    summary = outcome_table(load_summary())
except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.code('python -m fraudshield.fraud_ml.run\npython -m fraudshield.orchestration.run',language='powershell')
    st.stop()

catalog = catalog_frame()
summary = summary.merge(catalog[['case_id','description']],on='case_id',how='left')
with st.sidebar:
    st.header('Investigation controls')
    selected = st.selectbox('Select scenario',summary.case_id.tolist())
    st.caption('Ground-truth labels appear only in evaluation views, never as model inputs.')
    st.markdown('**Pipeline**')
    st.caption('Isolation Forest → Behavioral Detection → NetworkX → RAG → Risk/Critic → Report')

tx, report = load_case(selected)
case_row = summary.loc[summary.case_id.eq(selected)].iloc[0]
tabs = st.tabs(['Overview','Case investigation','Graph network','RAG & evidence','Risk & critic','Reports'])
with tabs[0]:
    st.subheader('Investigation portfolio')
    a,b,c,d = st.columns(4)
    a.metric('Cases',len(summary))
    b.metric('Enhanced alerts',int(summary.model_flagged.sum()))
    c.metric('Correctly detected positives',int((summary.evaluation_outcome=='TP').sum()))
    d.metric('False-positive cases',int((summary.evaluation_outcome=='FP').sum()))
    left,right=st.columns(2)
    with left:
        st.markdown('**Evaluation outcomes — synthetic labels**')
        st.bar_chart(summary.evaluation_outcome.value_counts().reindex(['TP','FP','TN','FN'],fill_value=0))
    with right:
        st.markdown('**Investigation priority distribution**')
        st.bar_chart(summary.priority.value_counts().reindex(['High','Medium','Low'],fill_value=0))
    st.dataframe(summary[['case_id','pattern','expected_suspicious','raw_ml_flagged','model_flagged','behavioral_patterns','priority','risk_score','evaluation_outcome']] if {'raw_ml_flagged','behavioral_patterns'}<=set(summary.columns) else summary,
                 use_container_width=True,hide_index=True)
    st.download_button('Download portfolio CSV',summary.to_csv(index=False).encode(),file_name='fraudshield_case_summary.csv',mime='text/csv')
with tabs[1]:
    st.subheader(f'{selected} — {case_row.description}')
    a,b,c,d=st.columns(4)
    a.metric('Transactions',len(tx)); b.metric('Observed volume (USD)',f'${tx.amount.sum():,.2f}')
    c.metric('Enhanced alert','Yes' if bool(case_row.model_flagged) else 'No')
    d.metric('Triage priority',str(case_row.priority))
    st.markdown('**Detection comparison**')
    st.write({'Raw Isolation Forest alert':bool(case_row.get('raw_ml_flagged',False)),
              'Behaviorally corroborated alert':bool(case_row.model_flagged),
              'Detected patterns':case_row.get('behavioral_patterns','')})
    with st.expander('Behavioral detector diagnostics',expanded=True):
        st.json(report.get('detection_diagnostics',{}))
    st.markdown('**Transaction timeline**')
    st.dataframe(tx[['tx_id','timestamp','sender','receiver','amount']].sort_values('timestamp'),
                 use_container_width=True,hide_index=True)
with tabs[2]:
    st.subheader(f'Directed account transfers — {selected}')
    st.caption('Arrows show recorded sender → receiver. Red marks the transactions flagged by the integrated workflow; gray is context.')
    show_only=st.checkbox('Show only flagged transactions',value=False)
    flagged=report.get('flagged_transaction_ids',[])
    graph_tx=tx.loc[tx.tx_id.astype(str).isin(set(flagged))] if show_only else tx
    if graph_tx.empty:
        st.warning('No flagged transactions for this case. Uncheck the filter to see the observed network.')
    else:
        st.plotly_chart(directed_graph(graph_tx,flagged),use_container_width=True)
    st.caption(f"Candidate temporal paths: {report.get('graph_temporal_paths',0)} | Structural cycles: {report.get('structural_cycles',0)}. Cycles alone do not prove suspicious circular movement.")
with tabs[3]:
    st.subheader('Retrieved guidance and evidence provenance')
    st.caption('Guidance documents provide context; they do not verify individual transfers or prove fraud.')
    st.write('Guidance source IDs:',report.get('guidance_source_ids',[]))
    ev=report.get('evidence_review',{})
    st.markdown('**Verified guidance references**'); st.json(ev.get('verified_guidance',[]))
    st.markdown('**Validated chronological paths**'); st.json(ev.get('validated_temporal_paths',[]))
    st.markdown('**Rejected paths**'); st.json(ev.get('rejected_temporal_paths',[]))
with tabs[4]:
    st.subheader('Risk assessment and independent critic')
    risk=report.get('risk',{}); critic=report.get('critic',{})
    a,b,c=st.columns(3)
    a.metric('Heuristic priority score',f"{risk.get('score','—')}/100")
    b.metric('Priority',risk.get('priority','—'))
    c.metric('Critic consistency check','Passed' if critic.get('approved') else 'Needs review')
    st.warning('Score is not a probability of fraud. All cases remain pending human investigation.')
    st.markdown('**Risk indicators**'); st.json(risk.get('indicators',[]))
    st.markdown('**Critic issues**'); st.json(critic.get('issues',[]))
    st.markdown('**Known uncertainties**'); st.json(critic.get('uncertainties',[]))
    st.write('Recommendation:',report.get('recommendation','Human investigation required.'))
with tabs[5]:
    st.subheader('Export evidence-backed case report')
    st.download_button('Download case report (JSON)',report_json(report),file_name=f'{selected}_investigation.json',mime='application/json')
    st.download_button('Download case transactions (CSV)',tx.to_csv(index=False),file_name=f'{selected}_transactions.csv',mime='text/csv')
    st.json(report)
    st.caption('Reports are generated by the existing Milestone 5.1 orchestration; the dashboard does not independently reclassify cases.')
