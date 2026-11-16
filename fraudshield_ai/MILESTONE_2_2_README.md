# FraudShield AI — Milestone 2.2

Integrated with Milestone 1 Fraud ML and Milestone 2 Graph Intelligence.

## Run in PyCharm (project root)

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.graph_intelligence.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

Open `outputs/graph_intelligence/focused_cases/investigations.html` in Edge/Chrome. Select a transaction. The embedded case page shows directional arrows near receiver accounts, numbered evidence transactions, hover detail, an investigation summary, and a chronological evidence table. Use Plotly's **Hide context** / **Show context** controls when context transfers exist.

## Key changes

- `fraudshield/graph_intelligence/focused.py`: `investigation_summary`, directed evidence arrows, numbered evidence markers, context toggles, standalone case summary and evidence table.
- `tests/test_focused_graph.py`: added tests for arrows, summary, and HTML case output.
- Per-case JSON now includes `summary`.

## Interpretation caveats

- Arrows show recorded transfer direction, not proof that the same money moved onward.
- Numbers sort observed evidence transactions by timestamp; branches may appear.
- Volume is the sum of observed transfer amounts and can double-count money as it moves.
- Structural cycles are not necessarily time-respecting circular transfers.
