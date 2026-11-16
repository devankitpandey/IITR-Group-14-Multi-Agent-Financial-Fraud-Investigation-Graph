"""Presentation-only portfolio analytics; no prediction or risk modification."""
from __future__ import annotations
import pandas as pd

OUTCOMES = ('TP', 'FP', 'TN', 'FN')

def portfolio_metrics(summary: pd.DataFrame) -> dict:
    counts = summary['evaluation_outcome'].value_counts().reindex(OUTCOMES, fill_value=0)
    tp, fp, tn, fn = (int(counts[k]) for k in OUTCOMES)
    def ratio(n, d):
        return n / d if d else None
    return {'cases': len(summary), 'alerts': int(summary['model_flagged'].sum()),
            'tp': tp, 'fp': fp, 'tn': tn, 'fn': fn,
            'precision': ratio(tp, tp+fp), 'recall': ratio(tp, tp+fn),
            'specificity': ratio(tn, tn+fp), 'f1': ratio(2*tp, 2*tp+fp+fn)}

def filter_cases(summary: pd.DataFrame, priorities=(), outcomes=(), patterns=(), search='') -> pd.DataFrame:
    df = summary.copy()
    for field, values in [('priority', priorities), ('evaluation_outcome', outcomes), ('pattern', patterns)]:
        if values:
            df = df[df[field].isin(values)]
    if search.strip():
        needle = search.strip().casefold()
        cols = [c for c in ('case_id','pattern','description') if c in df]
        mask = pd.Series(False, index=df.index)
        for c in cols:
            mask |= df[c].fillna('').astype(str).str.casefold().str.contains(needle, regex=False)
        df = df[mask]
    return df

def chronological_transfers(tx: pd.DataFrame) -> pd.DataFrame:
    result = tx[['tx_id','timestamp','sender','receiver','amount']].copy()
    result['timestamp'] = pd.to_datetime(result['timestamp'], errors='coerce')
    return result.sort_values(['timestamp','tx_id'], kind='stable').reset_index(drop=True)

def comparison_frame(summary: pd.DataFrame, case_ids) -> pd.DataFrame:
    cols = [c for c in ('case_id','pattern','expected_suspicious','model_flagged',
            'evaluation_outcome','priority','risk_score','behavioral_patterns') if c in summary]
    return summary.loc[summary.case_id.isin(case_ids), cols].copy()
