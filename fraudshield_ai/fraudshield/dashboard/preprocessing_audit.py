"""Upload audit inspired by Ankit Pandey's notebook (8ef5b78).
Diagnostic only: no automatic deduplication, FX conversion or label-based filtering.
"""
import pandas as pd


def audit(frame, normalized, meta, import_info, fingerprint):
    missing = frame.isna().sum()
    return {'source_sha256': fingerprint, 'source': import_info['source_member'],
            'partial': bool(import_info['partial']), 'dataset': meta['dataset'],
            'imported_rows': len(frame), 'accepted_rows': len(normalized),
            'excluded_rows': len(frame)-len(normalized),
            'invalid_rows': meta.get('dropped_invalid_rows', 0),
            'self_transfers': meta.get('excluded_self_transfers', 0),
            'duplicate_raw_rows_after_first': int(frame.duplicated().sum()),
            'missing_by_column': {str(k): int(v) for k,v in missing.items()},
            'time_resolution': meta['time_resolution'],
            'currency_policy': 'Native amounts unchanged; no FX conversion applied to model inputs.',
            'duplicate_policy': 'Exact raw duplicates reported, not automatically removed.'}


def show_audit(st, frame, normalized, manifest, key="post"):
    import json
    with st.expander('Data preprocessing & EDA audit', expanded=True):
        a,b,c,d = st.columns(4)
        a.metric('Imported', manifest['imported_rows'])
        b.metric('Accepted', manifest['accepted_rows'])
        c.metric('Excluded', manifest['excluded_rows'])
        d.metric('Repeated raw rows', manifest['duplicate_raw_rows_after_first'])
        if manifest['excluded_rows'] / max(1, manifest['imported_rows']) > .01:
            st.warning('More than 1% of imported rows excluded. Review quality before relying on findings.')
        st.caption(manifest['duplicate_policy'])
        st.dataframe(pd.DataFrame(list(manifest['missing_by_column'].items()), columns=['Column','Missing rows']), hide_index=True)
        currency = next((c for c in frame.columns if str(c).lower().replace(' ','_') in ('payment_currency','currency')), None)
        if currency is not None:
            st.bar_chart(frame[currency].fillna('Unknown').astype(str).value_counts())
            st.warning('Native currency amounts may not be comparable across currencies. No FX conversion applied.')
        else:
            st.caption('No payment currency field detected; currency is not inferred.')
        if 'label' in normalized:
            st.caption('Reference labels (evaluation only, not model inputs)')
            st.bar_chart(normalized.label.value_counts().sort_index())
        st.download_button('Download preprocessing audit JSON', json.dumps(manifest, indent=2), 'preprocessing_audit.json', 'application/json', key='audit_'+key)


def show_preprocessing_details(st, frame, normalized, meta, import_info, fingerprint):
    import json
    manifest = audit(frame, normalized, meta, import_info, fingerprint)
    st.subheader('Preprocessing — before agent execution')
    show_audit(st, frame, normalized, manifest, key="pre")
    records = meta.get('rejected_records', [])
    rejected = frame.iloc[[r['source_row']-1 for r in records]].copy()
    rejected.insert(0, 'audit_source_row', [r['source_row'] for r in records])
    rejected.insert(1, 'audit_rejection_reason', [r['reason'] for r in records])
    st.write('Validation steps and actual outcomes')
    st.dataframe(pd.DataFrame([
        ['Schema normalization', meta['dataset'], len(normalized)],
        ['Required fields, amount and timestamp validation', 'Excluded', meta['dropped_invalid_rows']],
        ['Self-transfer validation', 'Excluded', meta['excluded_self_transfers']],
        ['Exact duplicate detection', 'Reported, not removed', manifest['duplicate_raw_rows_after_first']],
        ['Final accepted transactions', 'Ready for agents', len(normalized)]
    ], columns=['Stage','Action','Rows']), hide_index=True)
    st.caption('Source row numbers are 1-based data rows, excluding the header. Native currency amounts are unchanged.')
    with st.expander('Rejected transactions and exact reasons', expanded=True):
        st.dataframe(rejected, hide_index=True)
        st.download_button('Download rejected transactions CSV', rejected.to_csv(index=False), 'rejected_transactions.csv', 'text/csv', key='pre_rejected')
    with st.expander('Exact duplicate records (retained)'):
        st.dataframe(frame.loc[frame.duplicated(keep=False)], hide_index=True)
    with st.expander('Cleaned canonical transactions', expanded=True):
        st.dataframe(normalized, hide_index=True)
        st.download_button('Download cleaned transactions CSV', normalized.to_csv(index=False), 'cleaned_transactions.csv', 'text/csv', key='pre_cleaned')
