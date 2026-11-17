# FraudShield AI — Milestone 1: Data & Fraud ML (Ankit's module)

## Open in PyCharm
Open the `fraudshield_ai` folder, set a Python 3.11 or 3.12 interpreter, install `requirements.txt` (including `joblib`), and set the project root as the working directory.

## One-command real execution

```bash
python -m fraudshield.fraud_ml.run
```

This generates 10,064 synthetic transactions across 500 accounts: 10,000 background payments and 64 injected transactions in 16 four-transfer scenarios. Scenarios include rapid pass-through, circular flow, unusual spikes, and legitimate high-value lookalikes.

Outputs:
- `outputs/fraud_ml/data/all_labeled.csv`: complete labeled synthetic data
- `outputs/fraud_ml/data/train.csv`, `validation.csv`, `test.csv`: scenario-group-disjoint splits
- `outputs/fraud_ml/data/validation_scored.csv`, `test_scored.csv`: scores, flags and reasons
- `outputs/fraud_ml/models/fraud_detector.joblib`: persisted Isolation Forest model
- `outputs/fraud_ml/metrics.json`: evaluation results

## Run tests

```bash
python -m pytest -q
```

## Source code map

- `fraudshield/fraud_ml/data_generator.py`: deterministic synthetic transactions and scenario injection
- `fraudshield/fraud_ml/feature_engineering.py`: feature schema and chronological features
- `fraudshield/fraud_ml/model_training.py`: train, score, save and reload
- `fraudshield/fraud_ml/evaluation.py`: precision, recall, F1, confusion counts and false-positive rate
- `fraudshield/fraud_ml/run.py`: real end-to-end command-line pipeline
- `fraudshield/fraud_ml/detector.py`: integration adapter preserving the existing `Detector.fit()` / `Detector.detect()` interface
- `fraudshield/fraud_ml/data.py`: integration adapter preserving existing `generate()` / `split_by_scenario()` callers
- `tests/test_fraud_ml_integrated.py`: real module tests

## PyCharm breakpoints

1. `data_generator.py` on `rows.append(...)` within the scenario loop: inspect `label`, `edges`, `amount`, `scenario_id`.
2. `feature_engineering.py` on `d['sender_prior_count']`: inspect chronological counts.
3. `model_training.py` on `self.model.fit(...)`: inspect training features.
4. `model_training.py` on `out['detection_score']`: inspect rule and anomaly contributions.
5. `evaluation.py` on `confusion_matrix(...)`: inspect labels and predicted flags.

## Data contract to Graph Intelligence / LangGraph

`Detector().fit(train).detect(test)` returns `list[fraudshield.schemas.Signal]` with `tx_id`, `score`, `reasons`. `Detector().score(test)` returns the scored transaction DataFrame, retaining original columns. The graph module can look up flagged transaction IDs in the same transaction dataset.

## Known limits — important for capstone defense

- All data are synthetic; high held-out recall reflects easy, high-value injected scenarios.
- Splits isolate scenario IDs, but background account IDs can occur across splits; this is not a fully entity-disjoint benchmark.
- Sender/receiver prior counts are computed from the supplied batch only; real-time production inference needs a persistent historical feature store and a strict temporal evaluation design.
- `detection_score` is a heuristic ranking score, **not a calibrated fraud probability**.
- `joblib.load()` uses Python pickle internally; only load trusted locally produced model files.
- The final integrated graph/RAG/agent system remains a later milestone. Existing adapters allow legacy modules to call the upgraded detector now.
