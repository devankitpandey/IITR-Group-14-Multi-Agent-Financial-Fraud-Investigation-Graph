"""Streamlit demo workspace for uploaded transaction investigations."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import pandas as pd
import streamlit as st
from fraudshield.dashboard.preprocessing_audit import audit, show_audit
from fraudshield.dashboard.screening_explain import build_ml_explanations, build_score_histogram
from fraudshield.dashboard.dataset_adapters import read_sample_upload, standardise
from fraudshield.dashboard.upload_workflow import (
    parse_upload, suggest_mapping, normalise, run_investigation, REQUIRED, OPTIONAL)

STAGES = ['Validation agent', 'ML anomaly agent', 'Behavior agent', 'NetworkX graph agent',
          'RAG guidance agent', 'Risk assessment agent', 'Critic agent', 'Reporting agent']



def show():
    st.header('📂 Upload & Live Multi-Agent Investigation')
    st.caption('Milestone 7 · Actual processing stages shown as they execute · No simulated progress')
    st.warning('Use public synthetic or anonymized data only. Community Cloud is not an approved repository for confidential banking transactions. Uploaded data and review decisions remain in this browser session; no team audit database is configured.')
    uploader = st.file_uploader('Upload transaction data', type=['csv', 'xlsx', 'zip', 'parquet'], help='Supports CSV, XLSX, Parquet and ZIP datasets. Max archive: 160 MB; first 25,000 rows are imported.')
    if uploader is None:
        st.info('Choose a dataset to start. The existing synthetic investigation dashboard remains available from the mode selector.')
        return
    data = uploader.getvalue()
    fingerprint = hashlib.sha256(data).hexdigest()
    try:
        frame, import_info = read_sample_upload(uploader.name, data)
    except Exception as ex:
        st.error(f'Unable to read upload: {ex}')
        return
    detected = import_info['dataset_detected']
    st.success(f'Loaded {len(frame):,} rows and {len(frame.columns):,} columns. Recognized format: {detected}.')
    st.caption(f'Source table: {import_info["source_member"]}. Import limit: {import_info["limit_rows"]:,} rows.')
    if import_info['partial']:
        st.warning('PARTIAL DATASET: imported the first 25,000 rows only. These findings do NOT represent the complete uploaded dataset.')
    st.dataframe(frame.head(12), use_container_width=True, hide_index=True)
    with st.expander('Map your transaction columns', expanded=True):
        suggestions = suggest_mapping(frame.columns)
        autodetect = st.checkbox('Use recognized dataset adapter', value=detected != 'Custom / unrecognized',
                                help='Automatically maps PaySim, SAML-D, IBM AMLworld, AMLSim and canonical FraudShield schemas.')
        cols = ['— Not present —'] + [str(c) for c in frame.columns]
        mapping = {}
        groups = st.columns(3)
        for i, key in enumerate((*REQUIRED, *OPTIONAL)):
            initial = suggestions.get(key)
            index = cols.index(initial) if initial in cols else 0
            value = groups[i % 3].selectbox(f'{key} {"*" if key in REQUIRED else "(optional)"}', cols,
                                              index=index, key=f'upload_{key}')
            mapping[key] = None if value == cols[0] else value
    network_ready = (autodetect and detected != 'Custom / unrecognized') or bool(mapping['sender'] and mapping['receiver'])
    if network_ready:
        st.info('Full-network mode: existing synthetic-trained ML model + behavioral detector + NetworkX + RAG + risk/critic. Graph analysis is limited to the first 1,500 chronologically sorted rows for demo performance; the UI states this explicitly.')
    else:
        st.info('Transaction-only mode: upload-specific exploratory Isolation Forest + RAG guidance + review. Graph and connected-transfer patterns cannot be computed without BOTH sender and receiver accounts. Fraud labels, if present, are never input features.')
    if autodetect and detected != 'Custom / unrecognized':
        try:
            preview, preview_meta = standardise(frame, detected)
            from fraudshield.dashboard.preprocessing_audit import show_preprocessing_details
            show_preprocessing_details(st, frame, preview, preview_meta, import_info, fingerprint)
        except Exception as exc:
            st.error(f'Preprocessing validation failed: {exc}')
            return
    else:
        st.caption('Detailed row-level rejection audit is available for recognized dataset adapters only.')
    if st.button('▶ Start multi-agent investigation', type='primary', use_container_width=True):
        try:
            if autodetect and detected != 'Custom / unrecognized':
                norm, adapter_meta = standardise(frame, detected)
                ready = True
            else:
                norm, ready = normalise(frame, mapping)
                adapter_meta = {'dataset':'Manual mapping', 'temporal_patterns_supported':True,
                                'time_resolution':'user-provided timestamp', 'notes':[],
                                'dropped_invalid_rows':0,'excluded_self_transfers':0}
            if not len(norm):
                raise ValueError('No rows to investigate after validation.')
        except Exception as exc:
            st.error(f'Input validation failed: {exc}')
            return
        state = {s: {'Agent': s, 'Status': 'Queued', 'Activity / actual result': '—'} for s in STAGES}
        progress_area = st.empty()
        def update(stage, status, message):
            state[stage] = {'Agent': stage, 'Status': status.upper(), 'Activity / actual result': message}
            progress_area.dataframe(pd.DataFrame(state.values()), hide_index=True, use_container_width=True)
        try:
            result = run_investigation(norm, ready,
                model_path=Path(__file__).resolve().parents[2] / 'outputs/fraud_ml/models/fraud_detector.joblib',
                event=update, temporal_patterns_supported=adapter_meta['temporal_patterns_supported'])
            result['preprocessing_audit'] = audit(frame, norm, adapter_meta, import_info, fingerprint)
            result['adapter_meta'] = adapter_meta
            result['import_info'] = import_info
            st.session_state['upload_result'] = result
            st.session_state['upload_filename'] = uploader.name
            st.session_state['upload_fingerprint'] = fingerprint
            st.session_state['upload_review'] = {}
            st.session_state['upload_log'] = []
            st.session_state['upload_agents'] = list(state.values())
            st.success('Investigation completed. All findings below are candidates, not confirmed fraud.')
        except Exception as exc:
            st.error(f'Investigation failed during execution: {type(exc).__name__}: {exc}')
            st.caption('Check the agent status table above for the last completed step. No results were fabricated.')
            return
    if st.session_state.get('upload_fingerprint') != fingerprint or 'upload_result' not in st.session_state:
        return
    r = st.session_state['upload_result']
    if 'preprocessing_audit' in r:
        show_audit(st, frame, r['scored'], r['preprocessing_audit'])
    with st.expander('Agent activity and execution evidence', expanded=True):
        st.dataframe(pd.DataFrame(st.session_state.get('upload_agents', [])), hide_index=True, use_container_width=True)
    headings = st.tabs(['Investigation overview', 'ML & transaction scores', 'Graph / behavior',
                         'RAG evidence', 'Risk & critic', 'Human verification', 'Export'])
    with headings[0]:
        a,b,c,d = st.columns(4)
        a.metric('Analyzed transactions', f'{r["count"]:,}')
        b.metric('Raw ML anomalies', f'{len(r["raw_anomaly_ids"]):,}')
        c.metric('Pattern-linked candidates', len(r['signals']))
        d.metric('Review queue', len(r['queue']))
        st.caption(r['ml_note'])
        meta = r.get('adapter_meta',{})
        st.info(f'Dataset: {meta.get("dataset")} · Timing: {meta.get("time_resolution")} · '
                f'Temporal behavioral rules: {"enabled" if meta.get("temporal_patterns_supported") else "disabled"} · '
                f'Analyzed {r["count"]:,} / imported {r.get("import_info",{}).get("loaded_rows",r["count"]):,} rows.')
        for note in meta.get('notes',[]): st.caption('• ' + note)
        if r.get('import_info',{}).get('partial'):
            st.warning('Partial import. Results cover the first 25,000 rows, not the entire dataset.')
        st.dataframe(r['queue'].head(100), hide_index=True, use_container_width=True)
        st.caption('Only first 100 queue rows are previewed; downloadable CSV includes all candidates.')
    with headings[1]:
        st.subheader('ML screening: explainable investigation candidates')
        st.caption('A model anomaly is not a fraud classification or probability. Explanations below identify observable screening rules or model decisions, NOT causal feature attributions.')
        explained, cutoff = build_ml_explanations(r)
        total = len(explained)
        raw = int(explained.flagged.astype(bool).sum())
        a,b,c = st.columns(3)
        a.metric('Transactions screened', f'{total:,}')
        b.metric('ML anomalies flagged', f'{raw:,}')
        c.metric('Not flagged by ML', f'{total - raw:,}')
        st.info(cutoff['policy'])
        st.caption(cutoff['formula'])
        if r['graph_ready']:
            st.caption(f'Behavioral corroboration is assessed on at most the first {r["analyzed_network_rows"]:,} chronologically ordered rows; outside this window, status is unknown, not cleared.')
        else:
            st.warning('Counterparty/network evidence is unavailable. ML flags are uncorroborated screening candidates and must be reviewed by a human.')
        filter_view = st.selectbox('Show transactions',
            ['All transactions', 'ML anomalies only', 'Not flagged by ML'], key='m7_ml_filter')
        shown = explained
        if filter_view == 'ML anomalies only':
            shown = explained.loc[explained.flagged.astype(bool)]
        elif filter_view == 'Not flagged by ML':
            shown = explained.loc[~explained.flagged.astype(bool)]
        columns = ['tx_id','timestamp','amount','anomaly_score','detection_score','screening_result',
                   'screening_reason','behavioral_corroboration','investigation_status','flagged']
        st.dataframe(shown[columns].sort_values('detection_score', ascending=False).head(300),
                     hide_index=True, use_container_width=True)
        st.caption(f'Displaying up to 300 of {len(shown):,} matching transactions. Scores are not calibrated fraud probabilities.')
        st.download_button('Download explained ML screening CSV',
                           explained.to_csv(index=False).encode('utf-8'),
                           file_name='fraudshield_explained_ml_screening.csv', mime='text/csv')
        st.plotly_chart(build_score_histogram(explained, cutoff), use_container_width=True)
        st.caption('Sage bars fall below the applicable boundary; terracotta bars are on or above it. Threshold decisions use unrounded original scores.')
        if 'label' in r['scored']:
            st.caption('Provided reference labels are used ONLY for post-hoc evaluation and were excluded from model features. These may be synthetic labels rather than verified fraud findings.')
            st.dataframe(pd.crosstab(r['scored']['label'], r['scored']['flagged'],
                         rownames=['Provided label'], colnames=['Raw ML anomaly']), use_container_width=True)
    with headings[2]:
        if r['graph_ready']:
            st.subheader('Detected behavioral patterns')
            st.dataframe(pd.DataFrame(r['patterns']), hide_index=True, use_container_width=True) if r['patterns'] else st.info('No corroborated behavioral patterns detected.')
            g = r['graph']
            a,b = st.columns(2)
            a.metric('Chronological paths', len(g.get('temporal_paths', [])))
            b.metric('Structural cycles', len(g.get('cycles', [])))
            st.caption(f'Graph mode examined {r["analyzed_network_rows"]:,} / {r["count"]:,} chronological rows; output graph itself is bounded.')
            if not r.get('adapter_meta', {}).get('temporal_patterns_supported', True):
                st.warning('Source times are hourly or unknown-unit simulation ticks. Temporal chain and cycle durations cannot be verified; time-window behavioral alerts are disabled.')
            if g.get('edges'):
                from fraudshield.dashboard.data import directed_graph
                included = {e['tx_id'] for e in g['edges'][:30]}
                subset = r['scored'].loc[r['scored'].tx_id.astype(str).isin(included)].head(30)
                if not subset.empty:
                    st.plotly_chart(directed_graph(subset, [s.tx_id for s in r['signals']]), use_container_width=True)
            st.dataframe(pd.DataFrame(g.get('temporal_paths', [])), hide_index=True, use_container_width=True)
        else:
            st.warning('Graph unavailable: this dataset does not supply true sender and receiver account IDs. The application deliberately does not invent network edges.')
    with headings[3]:
        st.subheader('Local retrieval-augmented guidance')
        st.caption('This RAG implementation uses TF-IDF retrieval over the bundled guidance knowledge base, not an external generative LLM.')
        if r['evidence']:
            for e in r['evidence']:
                with st.expander(f'{e.source_id} · {e.section} · relevance {e.relevance:.3f}'):
                    st.write(e.excerpt)
        else:
            st.info('No matching guidance retrieved.')
    with headings[4]:
        risk = r['assessment']['risk']
        st.metric('Risk priority', risk['priority'])
        st.metric('Heuristic risk score', f'{risk["score"]}/100' if risk['score'] is not None else 'Not assessed')
        st.caption(r['assessment']['recommendation'])
        st.markdown('**Independent critic findings**')
        issues = r['assessment']['critic'].get('issues', [])
        if issues:
            for issue in issues: st.warning(issue)
        else: st.info('No internal evidence-consistency issues reported; this is not a fraud confirmation.')
    with headings[5]:
        st.subheader('Human-in-the-loop verification')
        st.caption('Reviewer decisions are recorded in session memory only; download the audit CSV before closing the browser. No external action, payment block or legal fraud determination is performed.')
        queue = r['queue']
        if queue.empty:
            st.info('There are no candidates requiring an automated-alert review. A human may still inspect the complete transaction table.')
        else:
            ids = queue.tx_id.astype(str).tolist()
            chosen = st.selectbox('Candidate transaction ID', ids, key='m7_review_tx')
            item = queue.loc[queue.tx_id.astype(str).eq(chosen)].iloc[0]
            st.dataframe(pd.DataFrame([item.to_dict()]), hide_index=True, use_container_width=True)
            choices = ['Pending', 'Confirmed suspicious — needs further action', 'Cleared / legitimate', 'Escalate for further review']
            current = st.session_state['upload_review'].get(chosen, {})
            selected_decision = st.selectbox('Reviewer decision', choices,
                    index=choices.index(current.get('decision','Pending')), key='m7_decision')
            reviewer = st.text_input('Reviewer name / identifier', key='m7_reviewer')
            comment = st.text_area('Evidence and rationale (required)', key='m7_comment')
            if st.button('Save human review decision', type='primary'):
                if selected_decision == 'Pending' or not reviewer.strip() or not comment.strip():
                    st.error('Select a decision and provide reviewer identity and evidence-based justification.')
                else:
                    entry = {'transaction_id': chosen, 'decision': selected_decision, 'reviewer': reviewer.strip(),
                             'justification': comment.strip(), 'time_utc': datetime.now(timezone.utc).isoformat(),
                             'dataset_sha256': fingerprint}
                    st.session_state['upload_review'][chosen] = entry
                    st.session_state['upload_log'].append(entry)
                    st.success('Saved within this session. Export the audit log for durable retention.')
            if st.session_state['upload_review']:
                st.markdown('**Human decision register**')
                st.dataframe(pd.DataFrame(st.session_state['upload_review'].values()), hide_index=True, use_container_width=True)
    with headings[6]:
        st.subheader('Download investigation artifacts')
        st.download_button('Download scored transactions CSV', r['scored'].to_csv(index=False).encode(),
                           file_name='fraudshield_upload_scored.csv', mime='text/csv')
        st.download_button('Download candidate review queue CSV', r['queue'].to_csv(index=False).encode(),
                           file_name='fraudshield_review_queue.csv', mime='text/csv')
        st.download_button('Download human review audit CSV',
                           pd.DataFrame(st.session_state['upload_log'], columns=['transaction_id','decision','reviewer','justification','time_utc','dataset_sha256']).to_csv(index=False).encode(),
                           file_name='fraudshield_review_audit.csv', mime='text/csv')
        report = {'uploaded_filename': st.session_state.get('upload_filename'),
                  'dataset_sha256': fingerprint, 'analyzed_count': r['count'],
                  'graph_ready': r['graph_ready'], 'network_rows_analyzed': r['analyzed_network_rows'],
                  'raw_anomaly_count': len(r['raw_anomaly_ids']), 'pattern_count': len(r['patterns']),
                  'candidate_count': len(r['queue']), 'risk_assessment': r['assessment'],
                  'retrieved_guidance': [{'source_id': e.source_id, 'section': e.section, 'relevance':e.relevance} for e in r['evidence']],
                  'warning':'Exploratory investigation, not a fraud determination. Review decisions require human justification.'}
        st.download_button('Download investigation summary JSON', json.dumps(report, indent=2, default=str).encode(),
                           file_name='fraudshield_investigation_summary.json', mime='application/json')
