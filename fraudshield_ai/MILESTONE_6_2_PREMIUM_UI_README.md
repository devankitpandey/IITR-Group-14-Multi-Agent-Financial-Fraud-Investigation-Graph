# FraudShield AI — Milestone 6.2 Premium UI

This is a **presentation-only** upgrade of the uploaded Milestone 6.1 project.

## Changes
- Dark graphite / emerald / cyan / amber / coral visual system
- Executive header and redesigned investigation sidebar
- Colourful KPI cards and tab navigation
- Dark-compatible Plotly confusion matrix, transaction timeline and risk gauge
- Streamlit theme configuration in `.streamlit/config.toml`

The existing fraud ML, graph intelligence, RAG, risk evaluation, LangGraph
orchestration, analytics, case comparison, data and tests are retained.
No synthetic predictions or risk scores have been recalculated.

## Run (from fraudshield_ai)
```powershell
python -m pip install -r requirements.txt
python -m streamlit run fraudshield/dashboard/app.py
```

If outputs are missing:
```powershell
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
```

## Tests
```powershell
python -m pytest -q
```

The package excludes the local `.venv`, PyCharm `.idea`, and Python caches.
Use your existing Python environment. The full suite must be run locally.

## Deployment note
The included `outputs/` files contain synthetic demonstration data.
Before publishing to a public repository, review files and ensure no secrets
or confidential data have been added.
