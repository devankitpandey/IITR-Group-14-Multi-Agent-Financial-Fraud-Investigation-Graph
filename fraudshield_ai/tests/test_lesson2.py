import pandas as pd
from fraudshield.fraud_ml.data import generate, split_by_scenario
from fraudshield.fraud_ml.detector import Detector, features

def test_feature_columns_and_no_missing():
    x = features(generate(50))
    assert list(x.columns) == ['log_amount', 'sender_prior_count', 'receiver_prior_count', 'hour_sin', 'hour_cos']
    assert x.notna().all().all()

def test_detector_output_and_bounds():
    train, test = split_by_scenario(generate(300))
    detector = Detector().fit(train)
    scored = detector.score(test)
    assert len(scored) == len(test)
    assert scored.score.between(0, 1).all()
    assert set(scored.tx_id) == set(test.tx_id)

def test_known_high_amount_rule():
    train = generate(300)
    detector = Detector().fit(train)
    test = pd.DataFrame([{'tx_id':'CHECK-1','sender':'A','receiver':'B','amount':9800,'timestamp':'2026-01-01 10:00:00'}])
    result = detector.score(test)
    assert result.iloc[0]['rule'] == 1
