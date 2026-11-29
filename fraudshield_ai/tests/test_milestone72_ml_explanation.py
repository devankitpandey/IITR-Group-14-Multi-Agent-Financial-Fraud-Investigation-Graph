"""Regression checks for explanatory ML view, without inventing feature attribution."""
import numpy as np
import pandas as pd
from fraudshield.dashboard.screening_explain import build_ml_explanations, build_score_histogram


def test_saved_model_mode_uses_065_cutoff_and_observable_rules():
    scored = pd.DataFrame({'tx_id':['a','b'], 'flagged':[True,False], 'amount':[9000,5],
        'anomaly_score':[0.12,-0.1], 'detection_score':[0.9,0.3],
        'reasons':[['model_anomaly','high_amount'],[]]})
    shown, cfg = build_ml_explanations({'scored':scored,'graph_ready':True,
                                        'signals':[], 'analyzed_network_rows':2})
    assert cfg['score_col']=='detection_score'
    assert cfg['threshold']==0.65
    assert 'High-amount rule' in shown.loc[0,'screening_reason']
    assert 'Positive Isolation Forest' in shown.loc[0,'screening_reason']
    assert shown.loc[1,'screening_result']=='Not flagged by ML'
    assert 'Not established' in shown.loc[1,'behavioral_corroboration']
    fig = build_score_histogram(shown, cfg)
    assert fig.layout.shapes and fig.layout.shapes[0].x0==0.65


def test_upload_fitted_mode_uses_real_iforest_boundary_not_065():
    scored = pd.DataFrame({'tx_id':['a','b'], 'flagged':[True,False],
        'anomaly_score':[0.13,-0.2], 'detection_score':[0.76,0.1]})
    shown, cfg = build_ml_explanations({'scored':scored,'graph_ready':False,'signals':[]})
    assert cfg['score_col']=='anomaly_score'
    assert cfg['threshold']==0
    assert 'NO 0.65' in cfg['policy']
    assert shown['behavioral_corroboration'].str.contains('Unavailable').all()
    assert shown.loc[0,'investigation_status']=='Awaiting human verification'
    fig = build_score_histogram(shown,cfg)
    assert fig.layout.shapes and fig.layout.shapes[0].x0==0


def test_scores_and_labels_not_changed_by_explanation():
    original = pd.DataFrame({'tx_id':['x'], 'flagged':[True], 'anomaly_score':[.1],
                             'detection_score':[.7], 'label':[0]})
    shown,_=build_ml_explanations({'scored':original,'graph_ready':False,'signals':[]})
    assert np.isclose(shown.detection_score.iloc[0],.7)
    assert shown.label.iloc[0]==0
    assert 'screening_result' not in original
