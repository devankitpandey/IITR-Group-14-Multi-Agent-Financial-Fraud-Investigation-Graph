# Model card — Graph Intelligence (amlworld)

- **Artefact:** `models\graph_intel\graph_model.joblib` (HistGradientBoosting on graph features)
- **Trained:** 2026-11-29T19:20:04.496755+00:00 from `preprocessed_data.pkl` (sha256 `4d87d713a246622f…`)
- **Data:** notebook-00 canonical transactions, time-ordered 70/15/15 split; test is
  entity-disjoint from train-suspicious accounts (3,855 excluded accounts)
- **Features:** 50 graph/behavioural features
  (fan-in/out, pass-through, community risk from train labels only); labels never used as inputs
- **Train rows:** 1,000,000 (2,855 positive)
- **Test PR-AUC:** 0.1005 | recall@top-0.1%: 0.1216 |
  precision@top-0.1%: 0.2018
- **Use:** loaded by the Supervisor's Graph Intelligence Agent for case-level account
  risk; deterministic, no LLM on the scoring path
