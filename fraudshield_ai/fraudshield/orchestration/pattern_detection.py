"""Milestone 5.1: auditable, label-blind behavioral pattern triage.

Rules generate *investigation candidates*, not fraud findings. They are intentionally
conservative and are not calibrated against real financial data.
"""
from __future__ import annotations
from collections import defaultdict
import pandas as pd
from fraudshield.schemas import Signal


def detect_patterns(df: pd.DataFrame, window_minutes: int = 30) -> list[dict]:
    required = {'tx_id', 'sender', 'receiver', 'amount', 'timestamp'}
    if required - set(df.columns):
        raise ValueError(f'Missing columns: {sorted(required - set(df.columns))}')
    if df.tx_id.isna().any() or df.tx_id.duplicated().any():
        raise ValueError('Transaction IDs must be present and unique')
    d = df[list(required)].copy()
    d['timestamp'] = pd.to_datetime(d.timestamp, errors='raise')
    d['amount'] = pd.to_numeric(d.amount, errors='raise')
    if d.timestamp.isna().any() or d.amount.isna().any() or (d.amount <= 0).any():
        raise ValueError('Invalid timestamp or amount')
    d = d.sort_values(['timestamp', 'tx_id']).reset_index(drop=True)
    records = d.to_dict('records')
    found: dict[tuple, dict] = {}

    def add(kind, rows, explanation, strength):
        ids = tuple(sorted(str(r['tx_id']) for r in rows))
        if len(ids) < 2:
            return
        key = (kind, ids)
        found[key] = {'pattern': kind, 'tx_ids': list(ids), 'score': strength,
                      'explanation': explanation}

    # Time-respecting chains: 4 consecutive transfers in <=30 minutes.
    by_sender = defaultdict(list)
    for r in records:
        by_sender[str(r['sender'])].append(r)

    def traverse(path, visited):
        if len(path) == 4:
            accounts = [str(path[0]['sender'])] + [str(r['receiver']) for r in path]
            circular = accounts[-1] == accounts[0]
            kind = 'rapid_circular_flow' if circular else 'rapid_pass_through'
            add(kind, path, 'Four continuous transfers within the time window', .90 if circular else .85)
            return
        last = path[-1]
        for nxt in by_sender[str(last['receiver'])]:
            tid = str(nxt['tx_id'])
            if tid in visited or nxt['timestamp'] < last['timestamp']:
                continue
            if (nxt['timestamp'] - path[0]['timestamp']).total_seconds() > window_minutes * 60:
                continue
            # Avoid reusing intermediate accounts except to close a cycle.
            accounts = [str(path[0]['sender'])] + [str(r['receiver']) for r in path]
            if str(nxt['receiver']) in accounts and not (len(path) == 3 and str(nxt['receiver']) == accounts[0]):
                continue
            traverse(path + [nxt], visited | {tid})

    for r in records:
        traverse([r], {str(r['tx_id'])})

    # Sliding windows avoid dependence on scenario names or row ordering.
    for i, first in enumerate(records):
        window = []
        for r in records[i:]:
            if (r['timestamp'] - first['timestamp']).total_seconds() > window_minutes * 60:
                break
            window.append(r)
        if len(window) < 4:
            continue
        outgoing = defaultdict(list)
        incoming = defaultdict(list)
        directed_pairs = defaultdict(list)
        undirected_pairs = defaultdict(list)
        for r in window:
            u, v = str(r['sender']), str(r['receiver'])
            outgoing[u].append(r)
            incoming[v].append(r)
            directed_pairs[(u, v)].append(r)
            undirected_pairs[tuple(sorted((u, v)))].append(r)
        for group in outgoing.values():
            if len({str(r['receiver']) for r in group}) >= 4 and sum(float(r['amount']) for r in group) >= 30000 and min(float(r['amount']) for r in group) >= 7000:
                add('high_value_fan_out', group, 'Four distinct recipients and large aggregate outflow', .78)
        for group in incoming.values():
            if len({str(r['sender']) for r in group}) >= 4 and sum(float(r['amount']) for r in group) >= 20000:
                add('rapid_fan_in', group, 'Four distinct senders funding one recipient rapidly', .76)
        for group in directed_pairs.values():
            if len(group) >= 6 and all(1000 <= float(r['amount']) < 3000 for r in group):
                add('repeated_split_payments', group, 'Six medium-sized same-direction transfers in a short window', .74)
        for group in undirected_pairs.values():
            if len(group) >= 6 and len({(str(r['sender']), str(r['receiver'])) for r in group}) >= 2:
                add('rapid_repeated_pair', group, 'Six alternating transfers between the same two accounts', .73)
    # Retain maximal evidence set per pattern to avoid duplicate sub-windows.
    maximal = []
    for item in sorted(found.values(), key=lambda p: (-len(p['tx_ids']), p['pattern'], p['tx_ids'])):
        ids = set(item['tx_ids'])
        if any(x['pattern'] == item['pattern'] and ids <= set(x['tx_ids']) for x in maximal):
            continue
        maximal.append(item)
    return sorted(maximal, key=lambda x: (x['pattern'], x['tx_ids']))


class BehavioralDetector:
    """Preserves the saved ML model, but gates case alerts on corroborated behavior.

    Raw ML flags remain in diagnostics. This avoids treating isolated high-value
    transactions as confirmed suspicious cases. No labels or scenario IDs used.
    """
    def __init__(self, model):
        self.model = model
        self.last_diagnostics = {}

    def detect(self, df):
        raw = self.model.score(df)
        patterns = detect_patterns(df)
        matches = defaultdict(list)
        for p in patterns:
            for txid in p['tx_ids']:
                matches[txid].append(p)
        signals = []
        for r in raw.itertuples():
            associated = matches.get(str(r.tx_id), [])
            if not associated:
                continue
            score = max(p['score'] for p in associated)
            reasons = sorted({p['pattern'] for p in associated})
            if bool(r.flagged):
                reasons.append('ml_corroboration')
            signals.append(Signal(tx_id=str(r.tx_id), score=float(score), reasons=reasons))
        self.last_diagnostics = {
            'raw_ml_flagged_ids': raw.loc[raw.flagged, 'tx_id'].astype(str).tolist(),
            'behavioral_patterns': patterns,
            'rule_alert_count': len(signals),
            'policy': 'behavioral corroboration required; exploratory synthetic thresholds'
        }
        return signals
