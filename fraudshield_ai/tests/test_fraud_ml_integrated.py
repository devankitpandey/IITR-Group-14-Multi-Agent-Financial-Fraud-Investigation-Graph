import numpy as np
import pytest
from fraudshield.fraud_ml.data_generator import generate_transactions,split_scenarios,SUSPICIOUS
from fraudshield.fraud_ml.feature_engineering import build_features,FEATURE_COLUMNS
from fraudshield.fraud_ml.model_training import FraudModel
from fraudshield.fraud_ml.evaluation import evaluate

@pytest.fixture(scope='module')
def sample():
    return generate_transactions(600,100,42)

def test_reproducibility_and_scenarios(sample):
    assert sample.equals(generate_transactions(600,100,42))
    assert sample.tx_id.is_unique
    assert SUSPICIOUS.issubset(set(sample.label))
    assert len(sample)==664
    assert len(set(sample.sender)|set(sample.receiver))<=100

def test_split_no_scenario_leakage(sample):
    splits=split_scenarios(sample)
    assert sum(map(len,splits.values()))==len(sample)
    ids=[set(x.scenario_id) for x in splits.values()]
    assert all(ids[i].isdisjoint(ids[j]) for i in range(3) for j in range(i+1,3))

def test_features_no_labels_and_validation(sample):
    x=build_features(sample)
    assert list(x.columns)==FEATURE_COLUMNS
    assert np.isfinite(x.to_numpy()).all()
    with pytest.raises(ValueError):build_features(sample.drop(columns=['amount']))

def test_train_save_reload_and_evaluate(sample,tmp_path):
    splits=split_scenarios(sample)
    model=FraudModel().fit(splits['train'])
    path=tmp_path/'fraud_detector.joblib'
    model.save(path)
    expected=model.score(splits['test'])
    actual=FraudModel.load(path).score(splits['test'])
    np.testing.assert_allclose(expected.detection_score,actual.detection_score)
    assert actual.flagged.dtype==bool
    assert actual.detection_score.between(0,1).all()
    metrics=evaluate(actual)
    assert metrics['tp']+metrics['fp']+metrics['tn']+metrics['fn']==len(actual)
