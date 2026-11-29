"""Milestone 7: on-demand uploaded transaction investigation.

The upload path is deliberately isolated from the synthetic demonstration pipeline.
No ground truth columns are used as model features. No results are called proven fraud.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import io
import numpy as np
import pandas as pd

REQUIRED = ('tx_id', 'amount', 'timestamp')
OPTIONAL = ('sender', 'receiver', 'label')
ALIASES = {
    'tx_id': ('tx_id', 'transaction_id', 'transactionid', 'trans_id', 'id'),
    'amount': ('amount', 'transaction_amount', 'transaction_amo', 'amt', 'trans_amount'),
    'timestamp': ('timestamp', 'transaction_date', 'transaction_datetime', 'trans_date_trans_time', 'date', 'datetime'),
    'sender': ('sender', 'sender_id', 'source', 'source_account', 'origin_account', 'src_acc', 'nameorig', 'user_id'),
    'receiver': ('receiver', 'receiver_id', 'destination', 'destination_account', 'target_account', 'dst_acc', 'namedest', 'merchant_id'),
    'label': ('is_fraud', 'fraud_label', 'fraud', 'label', 'isfraud'),
}


def suggest_mapping(columns):
    lookup = {str(x).strip().lower(): str(x) for x in columns}
    return {k: next((lookup[x] for x in names if x in lookup), None)
            for k, names in ALIASES.items()}


def parse_upload(filename: str, data: bytes, *, limit_bytes: int = 30 * 1024 * 1024):
    if len(data) > limit_bytes:
        raise ValueError('File is over 30 MB. Reduce or partition the data before uploading.')
    name = filename.lower()
    if name.endswith('.csv'):
        return pd.read_csv(io.BytesIO(data), low_memory=False)
    if name.endswith('.xlsx'):
        return pd.read_excel(io.BytesIO(data), engine='openpyxl')
    raise ValueError('Upload a CSV or XLSX file.')


def normalise(df: pd.DataFrame, mapping: dict) -> tuple[pd.DataFrame, bool]:
    missing = [c for c in REQUIRED if not mapping.get(c)]
    if missing:
        raise ValueError('Map required columns: ' + ', '.join(missing))
    selected = {k: v for k, v in mapping.items() if v}
    if len(set(selected.values())) != len(selected):
        raise ValueError('Each mapped column must be unique.')
    if any(v not in df.columns for v in selected.values()):
        raise ValueError('At least one mapped column is not present in the uploaded file.')
    d = df.rename(columns={v: k for k, v in selected.items()}).copy()
    if len(d) == 0:
        raise ValueError('The uploaded dataset is empty.')
    if len(d) > 100_000:
        raise ValueError('The demo limits investigations to 100,000 rows. Partition the file.')
    d['tx_id'] = d.tx_id.astype('string').str.strip()
    if d.tx_id.isna().any() or d.tx_id.eq('').any() or d.tx_id.duplicated().any():
        raise ValueError('Transaction IDs must be present and unique.')
    d['amount'] = pd.to_numeric(d.amount, errors='coerce')
    d['timestamp'] = pd.to_datetime(d.timestamp, errors='coerce', utc=True).dt.tz_convert(None)
    if d.amount.isna().any() or (~np.isfinite(d.amount)).any() or (d.amount <= 0).any():
        raise ValueError('Amounts must be numeric, finite, and strictly positive.')
    if d.timestamp.isna().any():
        raise ValueError('Every transaction must have a parseable timestamp.')
    graph_ready = bool(mapping.get('sender') and mapping.get('receiver'))
    if graph_ready:
        for col in ('sender', 'receiver'):
            d[col] = d[col].astype('string').str.strip()
            if d[col].isna().any() or d[col].eq('').any():
                raise ValueError(f'Account column {col} cannot contain missing IDs.')
        if d.sender.eq(d.receiver).any():
            raise ValueError('Self-transfers are not supported by the current graph engine.')
    if 'label' in d:
        labels = pd.to_numeric(d.label, errors='coerce')
        if labels.notna().all() and labels.isin([0, 1]).all():
            d['label'] = labels.astype(int)
        else:
            d = d.drop(columns=['label'])
    return d, graph_ready


def run_investigation(df: pd.DataFrame, graph_ready: bool, *, model_path: Path,
                      event: Callable[[str, str, str], None], max_graph_rows: int = 1500, temporal_patterns_supported: bool = True) -> dict:
    """Run real agent stages synchronously, emitting stage transitions to the UI.

    Graph mode invokes the existing ML, behavioral, graph, RAG and risk components.
    No-counterparty mode uses a newly fitted, exploratory Isolation Forest on
    available fields; it does not claim graph, temporal-chain or behavioral findings.
    """
    from sklearn.ensemble import IsolationForest
    from fraudshield.rag_evidence.retriever import Retriever
    from fraudshield.graph_intelligence.graph import investigate
    from fraudshield.risk_evaluation.engine import assess_case
    from fraudshield.schemas import Signal

    def update(stage, status, message):
        event(stage, status, message)

    update('Validation agent', 'running', 'Checking input schema and transaction counts')
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='raise', utc=True).dt.tz_convert(None)
    count = len(df)
    update('Validation agent', 'complete', f'{count:,} valid transactions; graph data: {"available" if graph_ready else "not available"}')
    update('ML anomaly agent', 'running', 'Calculating transaction anomaly scores')
    if graph_ready:
        from fraudshield.fraud_ml.model_training import FraudModel
        if not model_path.exists():
            raise FileNotFoundError(f'Saved model is missing: {model_path}. Run python -m fraudshield.fraud_ml.run first.')
        # Existing synthetic-trained model: scores are exploratory on any new domain.
        model = FraudModel.load(model_path)
        scored = model.score(df)
        ml_note = 'Existing synthetic-trained Isolation Forest; not calibrated to uploaded data.'
        raw_ids = scored.loc[scored.flagged, 'tx_id'].astype(str).tolist()
    else:
        # Separate uploaded-data exploratory model. Never invent a receiver ID.
        ordered = df.sort_values(['timestamp', 'tx_id']).copy()
        prior = ordered.groupby('sender').cumcount() if 'sender' in ordered else pd.Series(0, index=ordered.index)
        hours = ordered.timestamp.dt.hour + ordered.timestamp.dt.minute / 60
        features = pd.DataFrame({'log_amount': np.log1p(ordered.amount),
                                  'sender_prior_count': prior,
                                  'hour_sin': np.sin(2 * np.pi * hours / 24),
                                  'hour_cos': np.cos(2 * np.pi * hours / 24)}, index=ordered.index)
        if len(ordered) < 10:
            anomaly = np.zeros(len(ordered), dtype=float)
            flags = np.zeros(len(ordered), dtype=bool)
            ml_note = 'Fewer than 10 rows: anomaly fitting skipped; review only.'
        else:
            model = IsolationForest(n_estimators=100, contamination=.035, random_state=42, n_jobs=-1)
            model.fit(features)
            anomaly = -model.decision_function(features)
            flags = model.predict(features) == -1
            ml_note = 'Exploratory Isolation Forest fitted on this upload (amount, activity, time); not a calibrated fraud classifier.'
        scored = ordered.copy()
        scored['anomaly_score'] = anomaly
        scored['flagged'] = flags
        scored['detection_score'] = np.clip(.5 + 2 * anomaly, 0, 1)
        scored = scored.sort_index()
        raw_ids = scored.loc[scored.flagged, 'tx_id'].astype(str).tolist()
    update('ML anomaly agent', 'complete', f'{len(raw_ids):,} exploratory anomalies; {ml_note}')

    update('Behavior agent', 'running', 'Checking genuine transaction patterns and account connectivity')
    patterns = []
    signals = []
    analyzed_network_rows = 0
    if graph_ready:
        from fraudshield.orchestration.pattern_detection import BehavioralDetector
        # Behavioral search uses nested sliding windows; limit graph-mode demo inputs
        # explicitly rather than incorrectly claiming all rows were searched.
        window_df = df.sort_values(['timestamp', 'tx_id']).head(max_graph_rows).copy()
        analyzed_network_rows = len(window_df)
        detector = BehavioralDetector(model)
        if temporal_patterns_supported:
            signals = detector.detect(window_df)
            patterns = detector.last_diagnostics['behavioral_patterns']
        else:
            update('Behavior agent', 'unavailable', 'Time-window rules disabled: source timestamps are coarse or simulation ticks of unknown duration')
        msg = (f'{len(patterns)} patterns; {len(signals)} related transactions across first {analyzed_network_rows:,} chronological rows' if temporal_patterns_supported else 'No time-window pattern decisions: dataset temporal precision is insufficient')
        if len(df) > analyzed_network_rows:
            msg += f'; {len(df)-analyzed_network_rows:,} rows NOT analyzed for network patterns'
    else:
        msg = 'Not evaluated: genuine sender AND receiver IDs are required. No links are inferred.'
    update('Behavior agent', 'complete', msg)

    update('NetworkX graph agent', 'running', 'Tracing actual account-to-account edges where available')
    graph = {}
    if graph_ready:
        seed_ids = [s.tx_id for s in signals]
        if not seed_ids:
            in_window = set(window_df.tx_id.astype(str))
            seed_ids = [x for x in raw_ids if x in in_window][:30]
        graph = investigate(window_df, seed_ids, max_paths=24)
        if not temporal_patterns_supported:
            graph['temporal_paths'] = []
            graph['paths'] = []
            graph.setdefault('limitations', []).append('Temporal paths suppressed: simulation timestamp units are not verified.')
        update('NetworkX graph agent', 'complete', f'{len(graph.get("temporal_paths", []))} verifiable temporal paths, {len(graph.get("cycles", []))} structural cycles')
    else:
        update('NetworkX graph agent', 'unavailable', 'Not available: no receiver/counterparty field; no fabricated graph')

    update('RAG guidance agent', 'running', 'Retrieving source-attributed investigation guidance via local TF-IDF retrieval')
    retriever = Retriever()
    evidence = retriever.search_case(signals=signals, graph=graph, k=4) if graph_ready else retriever.search('transaction anomaly score uncertainty human investigation verification', k=4)
    update('RAG guidance agent', 'complete', f'{len(evidence)} source-attributed guidance references retrieved; no external LLM or web call')

    update('Risk assessment agent', 'running', 'Validating transaction-level evidence and prioritizing investigation')
    if graph_ready and temporal_patterns_supported:
        assessment = assess_case(window_df, signals, graph, evidence, case_id='UPLOAD')
    else:
        assessment = {'risk': {'score': None, 'priority': 'Unassessed', 'score_type': 'not_calibrated'},
                      'critic': {'approved': False, 'issues': ['Insufficient data for time-resolved behavioral corroboration' if graph_ready else 'No receiver ID; no graph or behavioral corroboration'], 'human_review_required': True},
                      'recommendation': 'Review unexplained anomalies manually; risk is unassessed, NOT low-risk or confirmed legitimate.'}
    update('Risk assessment agent', 'complete', f'Priority: {assessment["risk"]["priority"]}; no automatic fraud confirmation')

    update('Critic agent', 'running', 'Checking evidence gaps, limitations, and whether human review is required')
    issues = assessment['critic'].get('issues', [])
    update('Critic agent', 'complete', f'{len(issues)} evidence issue(s); every suspected finding requires human review')

    update('Reporting agent', 'running', 'Building the investigation summary and transaction review queue')
    # Candidate queue: behavior flags if full graph, anomaly candidates otherwise.
    candidate_ids = ([s.tx_id for s in signals] or raw_ids) if graph_ready else raw_ids
    queue = scored.loc[scored.tx_id.astype(str).isin(candidate_ids), ['tx_id','timestamp','amount', 'detection_score'] + (['sender'] if 'sender' in scored else []) + (['receiver'] if 'receiver' in scored else [])].copy()
    queue['ai_finding'] = ('Behavioral investigation candidate' if graph_ready and signals else 'Uncorroborated anomaly; review only')
    queue['review_status'] = 'Pending'
    update('Reporting agent', 'complete', f'{len(queue)} candidate transactions ready for human verification')
    return {'scored': scored, 'raw_anomaly_ids': raw_ids, 'patterns': patterns,
            'signals': signals, 'graph': graph, 'evidence': evidence, 'assessment': assessment,
            'queue': queue, 'count': count, 'graph_ready': graph_ready,
            'analyzed_network_rows': analyzed_network_rows, 'ml_note': ml_note}
