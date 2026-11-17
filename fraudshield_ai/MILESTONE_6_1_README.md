# FraudShield AI — Milestone 6.1

Dashboard-only extension of Milestone 6. No modifications to ML, graph, RAG, risk, or orchestration modules.

## Enhancements
- Case-level precision, recall, F1 and confusion matrix (synthetic evaluation)
- Portfolio filters: priority, outcome, pattern, and literal text search
- Chronological transfer timeline with recorded flagged status
- Compare 2–5 cases and export comparison CSV
- Existing report, network graph, evidence, and HTML export retained

## Run on Python 3.14 (PowerShell)
From the `fraudshield_ai` directory, using your existing Python 3.14 environment:

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
python -m pytest -q
python -m streamlit run fraudshield/dashboard/app.py
```

Open http://localhost:8501 . No external services required for the dashboard itself.

**Evaluation note:** Portfolio metrics are synthetic **case-level** outcomes, not held-out transaction-level ML scores.
