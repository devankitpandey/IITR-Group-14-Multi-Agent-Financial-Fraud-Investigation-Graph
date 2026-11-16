"""Lesson 2: inspect existing FraudShield detector and evaluate held-out labels."""
from pathlib import Path
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, precision_score, recall_score, f1_score
from fraudshield.fraud_ml.data import generate, split_by_scenario
from fraudshield.fraud_ml.detector import Detector, features

ROOT = Path(__file__).resolve().parents[1]
train, test = split_by_scenario(generate(n=10000, accounts=500, seed=42), seed=42)
assert set(train.scenario_id).isdisjoint(test.scenario_id)
assert train.tx_id.is_unique and test.tx_id.is_unique
print('Train:', len(train), 'Test:', len(test))
print('\nFeature preview (chronological order):\n', features(train).head().to_string())
model = Detector(seed=42).fit(train)
scored = model.score(test)
scored['predicted_flag'] = scored.score >= 0.65
scored['actual_suspicious'] = scored.label.isin(['rapid_pass_through', 'circular_flow', 'unusual_spike'])
print('\nConfusion matrix [normal, suspicious]:\n', confusion_matrix(scored.actual_suspicious, scored.predicted_flag, labels=[False, True]))
print('\n', classification_report(scored.actual_suspicious, scored.predicted_flag, zero_division=0))
print('False positive rate:', round(((~scored.actual_suspicious) & scored.predicted_flag).sum() / max((~scored.actual_suspicious).sum(), 1), 4))
print('\nFlagged transactions:\n', scored.loc[scored.predicted_flag, ['tx_id','amount','label','anomaly','rule','score']].head(15).to_string(index=False))
print('\nFalse positives:\n', scored.loc[scored.predicted_flag & ~scored.actual_suspicious, ['tx_id','amount','label','score']].head(10).to_string(index=False))
print('\nFalse negatives:\n', scored.loc[~scored.predicted_flag & scored.actual_suspicious, ['tx_id','amount','label','score']].head(10).to_string(index=False))
print('\nWarning: This lesson reproduces the project baseline. sender_count is computed independently per batch, not from persisted history; results depend on batch composition.')
