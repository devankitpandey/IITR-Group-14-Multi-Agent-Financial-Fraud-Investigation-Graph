# Milestone 7.2 — Explainable ML Screening

This release extends the Milestone 7.1 upload workspace and **does not change model scoring, behavior detection, RAG, graph, risk/critic or case outcomes**. It only changes the user-visible interpretation of raw ML screening results. The original Milestone 6.3 synthetic demonstration remains available.

## Open the ML panel

1. Install from `requirements.txt` in the project root.
2. Run `python -m streamlit run fraudshield/dashboard/app.py`.
3. Select **Upload & Live Investigation** and upload a supported dataset.
4. Start the multi-agent investigation, then open **ML & transaction scores**.

## What the added fields mean

- **Screening result:** Whether the raw ML anomaly detector flagged a transaction; **not** a fraud verdict.
- **Screening reason:** An observable scoring rule (for saved-model mode) or a relative outlier decision (for an upload-fitted model). This is not a feature attribution from Isolation Forest.
- **Behavioral corroboration:** Whether a detected behavioral candidate includes the transaction within the bounded graph-analysis window. Lack of a match does not mean the transaction is legitimate.
- **Investigation status:** Awaiting human verification; no automated confirmation of fraud.
- **Score histogram:** Transaction counts by screening score, with the correctly applicable decision cutoff. Sage indicates below-cutoff regions; terracotta indicates flagged-score regions.

## Critical distinction between the two screening modes

1. If both genuine sender and receiver accounts are available, the prototype uses the existing saved synthetic-trained model. The original **detection score cutoff is 0.65**. This remains an exploratory model on other datasets; it is not calibrated as a fraud probability.
2. In transaction-only mode, a new exploratory Isolation Forest is fitted on the uploaded sample and raw anomalies are identified by `predict() == -1`. Its anomaly decision boundary is **`-decision_function > 0`**, *not* 0.65. The 0–1 `detection_score` is a display score and must not be used as a decision cutoff in this mode.

Labels supplied with external datasets remain evaluation-only and are not used as model inputs.

## Performance and limitations

The existing import limits remain: up to 25,000 transactions are imported, and graph/behavior analysis uses up to 1,500 chronological rows when appropriate. Case-level behavioral corroboration outside that window is unknown. This is a research prototype, not a validated AML transaction decision engine.

## Tests

```powershell
python -m pytest -q tests/test_milestone72_ml_explanation.py tests/test_milestone7_adapters.py tests/test_milestone7_upload.py tests/test_milestone61_analytics.py tests/test_milestone6_dashboard.py
```
