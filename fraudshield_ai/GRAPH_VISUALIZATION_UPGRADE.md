# FraudShield AI — Graph Visualization Upgrade (Milestone 2.1)

This is the same integrated FraudShield AI project. Ankit's ML pipeline and Prajwal's graph investigation remain intact.

## Run from the project root in PyCharm

```powershell
python -m fraudshield.fraud_ml.run
python -m fraudshield.graph_intelligence.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

Open `outputs/graph_intelligence/focused_cases/investigations.html` in Edge or Chrome.
Choose any ML-flagged transaction from the selector. Hover over red transaction markers to inspect exact IDs, timestamps and amounts. Gray markers provide limited neighboring context. The previous full network remains at `outputs/graph_intelligence/account_network.html`.

Files generated per case: `case_<TX_ID>.html` (visualization) and `case_<TX_ID>.json` (machine-readable evidence). `case_index.json` indexes all cases.

## Important interpretation

A red transaction belongs to a candidate chronological path or is the seed transfer; it does **not** prove fraud or identify the same funds. Gray transfers are context. Path selection is limited and may omit relationships. Structural cycles are not guaranteed to be chronologically valid. Synthetic scenarios are for demonstration, not real-world accuracy claims.

## Debugging in PyCharm

Place breakpoints in `fraudshield/graph_intelligence/focused.py` at `focused_evidence(...)` and `make_focused_figure(...)`, then debug `fraudshield/graph_intelligence/run.py`. Inspect `path_ids`, `selected`, `context`, and `entries`.

## Integration contract

`investigate(df, flagged_ids)` remains unchanged. `export_focused_cases(df, seeds, output_dir)` adds optional presentation output; it does not modify model scores or risk judgments.
