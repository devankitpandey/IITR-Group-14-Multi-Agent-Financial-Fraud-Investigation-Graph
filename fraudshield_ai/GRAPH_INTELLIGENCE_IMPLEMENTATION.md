# FraudShield AI — Milestone 2 (Prajwal + Ankit integrated)

## PyCharm (Python 3.14)

Open the **fraudshield_ai** directory (the one containing `requirements.txt`). Use your existing interpreter and install requirements if needed.

```powershell
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.graph_intelligence.run
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q
```

The graph command reads **the actual saved ML model and held-out test dataset** from `outputs/fraud_ml/`. It scores transactions with the saved model and sends flagged transaction IDs into `investigate()`; it does not create a second independent demo dataset.

## Outputs

- `outputs/fraud_ml/` — Ankit's training datasets, saved model, and evaluation
- `outputs/graph_intelligence/graph_investigation.json` — graph evidence, paths, cycles, transaction IDs, and limitations
- `outputs/graph_intelligence/account_network.html` — interactive graph, open in browser
- `outputs/graph_intelligence/test_scored_with_ml.csv` — same test records with ML scores

## Ownership

- Ankit: `fraudshield/fraud_ml/` (existing code retained, timestamp warning fix only)
- Prajwal: `fraudshield/graph_intelligence/graph.py`, `visualization.py`, `run.py`
- Shared integration: `fraudshield/orchestration/workflow.py` already calls `investigate(df, flagged_ids)` and remains compatible.

## How graph investigation works

1. Build `nx.MultiDiGraph` to preserve repeated transfers between the same accounts.
2. Find sender and receiver accounts of ML-flagged transactions.
3. Expand to immediate neighbors (bounded).
4. Enumerate candidate paths of 2–5 transfers, enforcing chronological order and a maximum 60-minute gap between consecutive transfers.
5. Find directed structural cycles of at most 5 accounts. **Cycles are not necessarily chronological**.
6. Attach exact transaction IDs, amounts and timestamps to candidate paths.
7. Export evidence as JSON and an interactive HTML network.

## Important limitations

- A path/cycle is not proof of fraud or of the same funds moving through the chain.
- Synthetic background transfers can produce accidental cycles; a raw cycle count is not a meaningful fraud metric.
- Neighbor limits and maximum path count can omit relationships; inspect the output limitations.
- The graph operates on the held-out test partition only, not a complete historical account ledger.
- `split_scenarios()` is scenario-disjoint but **not entity-disjoint** and not a strict chronological holdout. Stronger evaluation is future work.
- The ML model's sender/receiver count features are calculated per scoring batch; historical feature persistence is future work.
- The standalone graph runner verifies the Ankit→Prajwal interface. Full dashboard/LLM/RAG integration remains a later milestone.

## Debug breakpoints

- `fraud_ml/model_training.py`: `FraudModel.score` — inspect `out.flagged` and `out.detection_score`.
- `graph_intelligence/run.py`: `seeds = ...` — inspect actual flagged IDs passed to graph analysis.
- `graph_intelligence/graph.py`: `sub = g.subgraph(nodes).copy()` — inspect selected accounts.
- `graph_intelligence/graph.py`: `temporal.append(...)` — inspect the exact chronological transaction chain.

## Independent test

```powershell
python -m pytest -q tests/test_graph_intelligence_integrated.py
```

The test fixture includes a rapid four-transfer cycle, a repeated A→B transfer, a late legitimate transfer and an unrelated transfer. It checks chronological path evidence, parallel edges, cycle detection, missing IDs, input validation and visualization.
