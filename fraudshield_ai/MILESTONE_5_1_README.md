# FraudShield AI — Milestone 5.1

## Scope
This is an additive enhancement to Milestone 5. Existing Fraud ML, NetworkX, RAG, risk engine, and LangGraph workflow files are unchanged. Only `fraudshield/orchestration/run.py` is updated to use the new `BehavioralDetector` adapter; the new implementation is `fraudshield/orchestration/pattern_detection.py`.

## How detection works
1. Load the original trained Isolation Forest model.
2. Score transactions with that unchanged model.
3. Detect behavioral patterns using amounts, timestamps, account relationships and transaction IDs only.
4. Issue an investigation signal only for transactions participating in one of those behavioral patterns.
5. Preserve raw ML flags and pattern evidence in each JSON report's `detection_diagnostics` and in `case_summary.csv`.
6. Pass signals to the existing Graph -> RAG -> Risk -> Critic LangGraph workflow.

The decision rule is intentionally a *corroboration gate*. A single anomalous invoice or high-value savings transfer is not automatically escalated. This can reduce false positives but may also miss genuine fraud without a matching pattern. It is not suitable for live blocking or production use.

## Running on Python 3.14 in PyCharm
From the project root:

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

Inspect `outputs/milestone5/case_summary.csv` and `outputs/milestone5/reports/<CASE-ID>.json`. Note that `model_flagged` is retained for backwards compatibility but in this milestone it means the **final gated alert**, not the raw ML flag. The `raw_ml_flagged` column and `raw_ml_flagged_ids` report field show the original model output. `expected_suspicious` is used only for evaluation, not for detection.

## Pattern thresholds (synthetic demonstration defaults)
- Rapid pass-through: four time-ordered, continuous transfers within 30 minutes.
- Circular: four transfers closing a chronological loop within 30 minutes.
- Fan-out: at least four distinct recipients, minimum $7,000 each, aggregate at least $30,000 within 30 minutes.
- Fan-in: at least four distinct senders, aggregate at least $20,000 within 30 minutes.
- Split: at least six same-direction transfers, each $1,000 to below $3,000 within 30 minutes.
- Repeated pair: at least six bidirectional transfers between the same two accounts within 30 minutes.

These are not regulatory thresholds. Cases with overlapping behavior may trigger multiple patterns. Labels and scenario IDs are never passed into the detector.

## Validation limitations
The 14 synthetic scenarios are designed around these pattern families, so high scores on this dataset are expected and may reflect overfitting to the scenario design. Test on independent, randomized, adversarial and realistic legitimate transaction histories before making broader claims. The existing risk engine may mark an unflagged case's critic review as unapproved because no verifiable ML signal exists; this is not a fraud determination. All cases remain human-review-only.
