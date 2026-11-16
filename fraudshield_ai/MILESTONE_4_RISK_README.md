# Milestone 4 — Risk, Critic & Evaluation (Sivaranjani)

This is an additive integration of Milestone 3. Existing ML, graph, RAG and LangGraph source files are unchanged. The existing orchestration's legacy `critic.py` remains intact; Milestone 5 will explicitly switch orchestration to the new risk engine after its integration tests are developed.

## PyCharm / PowerShell

From the project root, using the configured Python 3.14 interpreter:

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.graph_intelligence.run
python -m fraudshield.rag_evidence.run
python -m fraudshield.risk_evaluation.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

Open `outputs/risk_evaluation/case_assessment.json`.

## Design / safety

- Validates signal IDs against the input transaction table.
- Verifies path edges, continuity and chronological ordering using original transaction records.
- Rejects missing, duplicated and out-of-order path transaction IDs.
- Checks RAG citations against the six local synthetic academic guidance documents.
- Structural cycles are explicitly not proof of chronological circular flow.
- The risk score is a **heuristic triage priority**, not a calibrated fraud probability.
- A passing critic means the checks implemented here found no inconsistency; it is not a fraud determination.
- Every case requires human review; no blocking or autonomous accusation.
- Risk evaluation is case-level for the graph investigation batch, not individual-customer adjudication.
- No changes to working Milestone 3 modules. The original `risk_evaluation/critic.py` is preserved for backward compatibility; the new module is `risk_evaluation/engine.py`.

## Known limitations

- The synthetic test data are not representative of live banking transactions.
- Graph traversal is bounded and may miss other paths; some display edges are truncated.
- Retrieved guidance is academic and does not establish regulatory compliance.
- The risk weights are illustrative, not empirically calibrated.
- This stage does not claim the same funds move through a path.
