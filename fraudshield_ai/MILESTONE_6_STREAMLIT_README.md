# Milestone 6 — Aaryan's Streamlit Dashboard and Reporting

This is an additive, read-only user interface over the verified Milestone 5.1
pipeline. Existing fraud ML, graph, RAG, risk, orchestration and tests are unchanged.

## PyCharm / Python 3.14

From the `fraudshield_ai` project root, with your virtual environment active:

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
python -m streamlit run fraudshield/dashboard/app.py
```

Open the local URL printed by Streamlit (typically http://localhost:8501).
Run all tests in a separate PyCharm terminal with `python -m pytest -q`.

## What to inspect

- Overview: all 14 labeled synthetic cases, confusion categories and triage distribution.
- Case investigation: original ML flag vs corroborated detection, behavioral patterns and transaction table.
- Graph network: actual directed transfers, colored by flagged IDs. Filter flagged transfers.
- RAG: source IDs, validated paths and rejected paths from the existing report.
- Risk & critic: triage score, limitations, critic issues and human review requirement.
- Reports: JSON case report and CSV transactions downloadable from the browser.

## Important boundaries

Synthetic expected labels are shown **only for evaluation**. The dashboard
never uses them to determine alerts. Triage priority is not a fraud probability.
RAG guidance is context, not transaction proof. A graph cycle is not necessarily
an evidence-validated chronological circular flow. Total transaction volume
may double-count funds passing through multiple accounts.

## Troubleshooting

If you see 'Missing case_summary.csv', rerun
`python -m fraudshield.orchestration.run` from the project root.

If `streamlit` is not installed, run `python -m pip install -r requirements.txt`.

If port 8501 is busy, run
`python -m streamlit run fraudshield/dashboard/app.py --server.port 8502`.

The UI uses the existing synthetic scenario dataset, not uploaded customer data.
