"""Pure helper checks; no Streamlit server required."""
import json
import pandas as pd
import pytest
from fraudshield.dashboard.data import catalog_frame, outcome_table, directed_graph, report_json, load_case
from fraudshield.fraud_ml.scenario_catalog import generate_case

def test_catalog_has_14_cases():
    assert len(catalog_frame()) == 14

def test_outcome_classification():
    df=pd.DataFrame({'expected_suspicious':[True,True,False,False], 'model_flagged':[True,False,True,False]})
    assert outcome_table(df).evaluation_outcome.tolist()==['TP','FN','FP','TN']

def test_graph_uses_actual_transaction_ids():
    tx=generate_case('RAPID-CHAIN')
    fig=directed_graph(tx,[tx.tx_id.iloc[0]])
    assert len(fig.data)>0
    assert any(tx.tx_id.iloc[0] in str(tr.customdata) for tr in fig.data if tr.customdata is not None)

def test_graph_for_legitimate_case():
    assert len(directed_graph(generate_case('INVOICE')).data)>0

def test_report_json_roundtrip():
    assert json.loads(report_json({'human_review_required':True}))['human_review_required']

def test_unknown_case_rejected(tmp_path):
    with pytest.raises(ValueError,match='Unknown case'):
        load_case('../outside',tmp_path)
