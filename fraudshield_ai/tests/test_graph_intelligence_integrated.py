import pandas as pd
import pytest
from fraudshield.graph_intelligence.graph import build_graph, investigate
from fraudshield.graph_intelligence.visualization import make_figure


def fixture_transactions():
    return pd.DataFrame([
        ('T1', 'A', 'B', 9800, '2026-01-01 10:00'),
        ('T2', 'B', 'C', 9500, '2026-01-01 10:04'),
        ('T3', 'C', 'D', 9200, '2026-01-01 10:08'),
        ('T4', 'D', 'A', 9000, '2026-01-01 10:12'),
        ('T5', 'A', 'B', 100, '2026-01-03 10:00'),
        ('T6', 'X', 'Y', 200, '2026-01-01 11:00'),
    ], columns=['tx_id', 'sender', 'receiver', 'amount', 'timestamp'])


def test_parallel_edges_are_preserved():
    g = build_graph(fixture_transactions())
    assert g.number_of_edges() == 6
    assert g.number_of_edges('A', 'B') == 2


def test_temporal_chain_has_exact_transaction_evidence():
    r = investigate(fixture_transactions(), ['T1'], max_paths=30)
    assert any(p['tx_ids'] == ['T1', 'T2', 'T3'] for p in r['temporal_paths'])
    assert any(p['duration_minutes'] == 8 for p in r['temporal_paths'])
    assert any(set(c) == {'A', 'B', 'C', 'D'} for c in r['cycles'])


def test_late_transfer_not_misrepresented_as_fast_chain():
    r = investigate(fixture_transactions(), ['T5'], max_gap_minutes=10)
    assert not any('T5' in p['tx_ids'] and len(p['tx_ids']) > 1 for p in r['temporal_paths'])


def test_missing_seed_and_empty_graph():
    r = investigate(fixture_transactions(), ['DOES-NOT-EXIST'])
    assert r['unmatched_flagged_ids'] == ['DOES-NOT-EXIST']
    assert not r['paths']
    assert len(make_figure(r).data) == 0


def test_reject_duplicate_ids():
    df = fixture_transactions()
    df.loc[1, 'tx_id'] = 'T1'
    with pytest.raises(ValueError, match='unique'):
        investigate(df, ['T1'])


def test_visualization_has_transaction_evidence():
    r = investigate(fixture_transactions(), ['T1'])
    fig = make_figure(r)
    assert len(fig.data) == 3
    assert any('T1' in text for text in fig.data[2].text)
