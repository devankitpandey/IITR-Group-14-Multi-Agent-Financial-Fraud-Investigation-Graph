"""Additive integration tests for diverse positive/negative synthetic cases."""
import pandas as pd
import pytest
from fraudshield.schemas import Signal
from fraudshield.fraud_ml.scenario_catalog import CATALOG, generate_case, generate_catalog, export_catalog
from fraudshield.graph_intelligence.graph import build_graph, investigate
from fraudshield.orchestration.integrated import make_integrated_graph, investigate_case


class AllFlagged:
    def detect(self, df):
        return [Signal(tx_id=x,score=.9,reasons=['synthetic_test']) for x in df.tx_id]


class NoneFlagged:
    def detect(self, df):
        return []


def test_catalog_has_positive_and_negative_examples():
    assert len(CATALOG)>=12
    assert sum(bool(x[2]) for x in CATALOG)>=6
    assert sum(not bool(x[2]) for x in CATALOG)>=6


@pytest.mark.parametrize('case_id,pattern,expected,description', CATALOG)
def test_each_case_schema_and_unique_ids(case_id,pattern,expected,description):
    df=generate_case(case_id)
    assert not df.empty
    assert df.tx_id.is_unique
    assert (df.amount>0).all()
    assert df.scenario_id.eq(case_id).all()
    assert df.label.eq(pattern).all()
    assert pd.to_datetime(df.timestamp).notna().all()
    assert all(df.sender!=df.receiver)
    assert build_graph(df).number_of_edges()==len(df)


def test_merged_catalog_has_no_colliding_accounts_or_ids():
    df=generate_catalog()
    assert df.tx_id.is_unique
    for case_id in [x[0] for x in CATALOG]:
        assert df.loc[df.scenario_id==case_id,'sender'].str.startswith(case_id.replace('-','')).all()


def test_export_manifest(tmp_path):
    result=export_catalog(tmp_path)
    assert result['case_count']==len(CATALOG)
    assert (tmp_path/'manifest.json').exists()
    assert (tmp_path/'all_scenarios.csv').exists()


def test_rapid_chain_is_chronologically_valid():
    df=generate_case('RAPID-CHAIN')
    result=investigate(df,df.tx_id.tolist())
    assert any(len(p['tx_ids'])>=4 for p in result['temporal_paths'])


def test_slow_chain_not_mistaken_for_rapid_chain():
    df=generate_case('SLOW-CHAIN')
    result=investigate(df,df.tx_id.tolist(),max_gap_minutes=60)
    assert result['temporal_paths']==[]


def test_circular_flow_is_structural_not_automatically_proven_fraud():
    df=generate_case('CIRCULAR-FAST')
    result=investigate(df,df.tx_id.tolist())
    assert result['cycles']
    assert 'limitations' in result


def test_end_to_end_positive_case():
    report=investigate_case(generate_case('RAPID-CHAIN'),AllFlagged(),'RAPID-CHAIN')
    assert report['flagged_count']==4
    assert report['graph_temporal_paths']>0
    assert report['human_review_required'] is True
    assert report['evidence_review']['validated_temporal_paths']


def test_end_to_end_negative_case():
    report=investigate_case(generate_case('INVOICE'),NoneFlagged(),'INVOICE')
    assert report['flagged_count']==0
    assert report['model_flagged'] is False
    assert report['human_review_required'] is True
    assert report['critic']['approved'] is False  # no model signals: evidence insufficient
    assert report['review_attempts']==1


def test_unknown_case_rejected():
    with pytest.raises(ValueError):generate_case('UNKNOWN')


def test_empty_case_rejected():
    with pytest.raises(ValueError):investigate_case(generate_case('INVOICE').iloc[0:0],NoneFlagged(),'EMPTY')
