"""Behavioral detection tests use only transaction fields, never ground truth."""
import pytest
from fraudshield.fraud_ml.scenario_catalog import CATALOG, generate_case
from fraudshield.orchestration.pattern_detection import detect_patterns
from datetime import timedelta


@pytest.mark.parametrize('case_id,pattern,positive,description', CATALOG)
def test_expected_pattern_separation(case_id, pattern, positive, description):
    result = detect_patterns(generate_case(case_id))
    assert bool(result) == positive, (case_id, result)


def test_labels_do_not_affect_detection():
    df = generate_case('RAPID-CHAIN')
    baseline = detect_patterns(df)
    df['label'] = 'legitimate_ordinary'
    df['scenario_id'] = 'INVOICE'
    assert detect_patterns(df) == baseline


def test_slowed_chain_is_not_rapid():
    df = generate_case('RAPID-CHAIN')
    import pandas as pd
    from datetime import timedelta
    df['timestamp'] = [
        (pd.Timestamp('2026-03-01') + timedelta(days=int(i))).isoformat()
        for i in range(len(df))
    ]
    assert not detect_patterns(df)


def test_duplicate_id_rejected():
    df = generate_case('RAPID-CHAIN')
    df.loc[1, 'tx_id'] = df.loc[0, 'tx_id']
    with pytest.raises(ValueError, match='unique'):
        detect_patterns(df)
