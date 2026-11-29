"""Milestone 7 upload schema and truthful agent workflow smoke tests."""
from pathlib import Path
import io
import pandas as pd
import pytest
from fraudshield.dashboard.upload_workflow import parse_upload, suggest_mapping, normalise, run_investigation
from fraudshield.fraud_ml.scenario_catalog import generate_case


def test_kaggle_style_columns_and_no_fabricated_receiver():
    source = pd.DataFrame({'Transaction_ID':['T1','T2'], 'User_ID':['U1','U1'],
                           'Transaction_Amount':[35.0,52.0], 'Timestamp':['2026-01-01','2026-01-02']})
    mapping=suggest_mapping(source.columns)
    assert mapping['sender']=='User_ID'
    assert mapping['receiver'] is None
    norm,graph=normalise(source,mapping)
    assert not graph
    assert 'receiver' not in norm.columns


def test_malformed_rows_fail_validation():
    source=pd.DataFrame({'tx_id':['1','1'],'amount':[10,-2], 'timestamp':['2026-01-01','2026-01-02']})
    with pytest.raises(ValueError,match='unique'):
        normalise(source, {'tx_id':'tx_id','amount':'amount','timestamp':'timestamp'})


def test_csv_upload_and_mapping():
    src=pd.DataFrame({'Transaction_ID':['A'],'Transaction_Amount':[20], 'Timestamp':['2026-01-02']})
    result=parse_upload('example.csv',src.to_csv(index=False).encode())
    assert result.shape==(1,3)
    with pytest.raises(ValueError):parse_upload('example.exe',b'content')


def test_full_graph_mode_uses_existing_behavior_and_rag():
    path=Path(__file__).resolve().parents[1] / 'outputs/fraud_ml/models/fraud_detector.joblib'
    if not path.exists():pytest.skip('Saved model not present')
    events=[]
    df=generate_case('RAPID-CHAIN')
    result=run_investigation(df,True,model_path=path,event=lambda *a:events.append(a))
    assert result['graph_ready']
    assert result['patterns']
    assert result['queue'].shape[0]>0
    assert len(result['evidence'])>0
    assert len(events)==16
    assert all(e[1]=='complete' for e in events[1::2])


def test_no_receiver_never_invents_graph_or_fraud():
    df=generate_case('RAPID-CHAIN').rename(columns={'sender':'User_ID'}).drop(columns='receiver')
    events=[]
    result=run_investigation(df,False,model_path=Path('does-not-exist'),event=lambda *a:events.append(a))
    assert not result['graph_ready']
    assert not result['patterns']
    assert not result['graph']
    assert result['assessment']['risk']['priority']=='Unassessed'
    assert any(x[0]=='NetworkX graph agent' and x[1]=='unavailable' for x in events)
