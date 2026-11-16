# FraudShield AI — Milestone 5: Orchestration and Scenario Expansion

## What's preserved
All existing Milestone 4 files remain unchanged. The additions are:

- `fraudshield/fraud_ml/scenario_catalog.py`: 14 deterministic positive and negative scenarios.
- `fraudshield/orchestration/integrated.py`: a new, typed LangGraph pipeline.
- `fraudshield/orchestration/run.py`: run all scenarios using the saved ML model.
- `tests/test_milestone5_integration.py`: schema, graph, positive/negative, critic and integration tests.

## Run (PyCharm, Python 3.14)

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

## Outputs

- `outputs/milestone5/test_cases/manifest.json`: scenario descriptions and expected suspicious flags.
- `outputs/milestone5/test_cases/*.csv`: isolated, labeled test cases.
- `outputs/milestone5/case_summary.csv`: one row per case for the future Streamlit case selector.
- `outputs/milestone5/reports/*.json`: one evidence-checked investigation per case.

## Case types

Positive synthetic scenarios: rapid chain, fast circle, fan-out spike, fan-in burst, split transfers, repeated pair, low-value chain.

Negative / legitimate lookalikes: payroll, invoice, savings, slow chain, refund, ordinary payments, large lookalike.

**Caution:** Ground-truth labels are used for test evaluation only. The model will not necessarily flag every positive scenario; this is intentional and exposes false negatives. It may flag legitimate high-value transfers, exposing false positives. Do not tune thresholds on the held-out test set. Neither graph patterns nor RAG guidance establish fraud.

## Workflow

Detection -> graph investigation -> RAG retrieval -> validated risk assessment -> bounded critic review -> report. The workflow returns a report for flagged and unflagged cases. It does not automatically block payments or decide guilt.

## Known limitations

- The current ML features are per-input-batch; a persistent historical feature store is still needed.
- Some patterns such as fan-in, fan-out, and split transfers require dedicated graph/rule detectors; a chronological *path* detector alone is insufficient.
- The graph uses bounded traversal and structural cycles are not verified as chronological circular movement.
- The RAG knowledge base contains synthetic academic guidance, not official regulations.
- Human review is always required.
- The interactive Streamlit case selector and polished report layout belong to Milestone 6; the CSV/JSON interfaces are ready now.
