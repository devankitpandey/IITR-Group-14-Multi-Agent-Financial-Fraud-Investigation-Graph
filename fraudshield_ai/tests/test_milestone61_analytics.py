import pandas as pd
from fraudshield.dashboard.analytics import portfolio_metrics, filter_cases, chronological_transfers, comparison_frame

def sample():
    return pd.DataFrame({'case_id':['A','B','C','D'], 'pattern':['chain','invoice','chain','invoice'],
        'description':['fast chain','ordinary invoice','slow chain','large invoice'],
        'priority':['High','Low','Medium','Low'], 'risk_score':[80,10,40,20],
        'expected_suspicious':[True,False,True,False], 'model_flagged':[True,True,False,False],
        'evaluation_outcome':['TP','FP','FN','TN']})

def test_portfolio_metrics_all_outcomes():
    result=portfolio_metrics(sample())
    assert (result['tp'],result['fp'],result['fn'],result['tn']) == (1,1,1,1)
    assert result['precision']==0.5 and result['recall']==0.5 and result['f1']==0.5

def test_zero_denominator_is_not_fabricated():
    df=sample().iloc[[3]].copy()
    stats=portfolio_metrics(df)
    assert stats['precision'] is None and stats['recall'] is None

def test_filter_multiple_dimensions_and_literal_search():
    result=filter_cases(sample(), priorities=['Low'], outcomes=['FP'], patterns=['invoice'], search='ordinary')
    assert result.case_id.tolist()==['B']
    assert filter_cases(sample(), search='[').empty

def test_comparison_keeps_recorded_results():
    result=comparison_frame(sample(), ['A','D'])
    assert result.case_id.tolist()==['A','D']
    assert result.evaluation_outcome.tolist()==['TP','TN']

def test_timeline_orders_timestamps_without_inventing_transfers():
    tx=pd.DataFrame({'tx_id':['T2','T1'],'timestamp':['2026-01-02','2026-01-01'],
                     'sender':['A','B'],'receiver':['B','C'],'amount':[20,10]})
    assert chronological_transfers(tx).tx_id.tolist()==['T1','T2']
