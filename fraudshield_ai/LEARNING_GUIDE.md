# FraudShield AI — Hands-on Implementation Course

This is a companion to the existing project source. Work through one stage at a time; **do not treat synthetic labels as proof of real-world fraud**.

## 0. Environment and quick start

Windows PowerShell (from `fraudshield_ai`):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python generate_test_data.py
python evaluate.py
streamlit run app.py
```

Python 3.11 is a suggested compatible baseline; check package installation on your machine. If PowerShell blocks activation, use `.venv\Scripts\python.exe` for each Python command.

## 1. Module A — Ankit: data and fraud ML

**Read:** `fraudshield/fraud_ml/data.py`, then `detector.py`.

**Input:** a transaction table with `tx_id,sender,receiver,amount,timestamp`; `label` and `scenario_id` exist only for training/evaluation.

**Exercise:** Run `python generate_test_data.py`. Check counts and verify `scenario_id` groups do not overlap train/test. Study `np.random.default_rng`, lognormal amounts, injected scenario chains, and `GroupShuffleSplit`.

**Feature engineering:** `log_amount` dampens skew, `sender_count` counts prior sender transactions in timestamp order, `hour` captures time-of-day. `IsolationForest` fits without using labels. A simple high-amount rule is combined with anomaly score.

**Experiment:** Change `threshold` from 0.65 to 0.8; compare precision/recall with `python evaluate.py`. High value alone is not fraud: `LEGIT-PAYROLL` is a deliberate false-positive challenge.

**Important caveat:** The example detector recalculates sender counts on the scoring batch; for rigorous deployment, derive features from prior history and freeze preprocessing from training. Splitting by scenario does not guarantee background accounts are entity-disjoint.

## 2. Module B — Prajwal: graph intelligence

**Read:** `fraudshield/graph_intelligence/graph.py`.

A directed edge is a money transfer; edge attributes include `tx_id`, `amount`, `timestamp`. `MultiDiGraph` preserves multiple transfers between the same accounts. `investigate()` expands around flagged transaction endpoints and returns bounded nodes, edges, paths and cycles.

**Exercise:** Use `TX201,TX202,TX203` to find the E100 → F200 → G300 → E100 cycle. Use `TX101`–`TX104` for the four-transfer chain. The current graph path analysis does **not** enforce chronological order or amount conservation; implement those as an improvement.

## 3. Module C — Kishore: RAG evidence

**Read:** `fraudshield/rag_evidence/knowledge.json` and `retriever.py`.

Default mode retrieves demonstration passages using TF-IDF. Optional Chroma retrieval uses embeddings. A source reference must identify a document and section; never present example passages as official regulatory authority.

**Exercise:** Search for `circular flow`, inspect returned `source_id`, `section`, `excerpt`, and relevance. Replace example passages with properly licensed, verifiable source documents and test whether retrieved text actually supports each claim.

## 4. Module D — Sivaranjani: risk, critic and evaluation

**Read:** `fraudshield/risk_evaluation/critic.py` and `evaluate.py`.

Risk is a prioritization indicator, not guilt. Critic checks evidence and records uncertainties; it may request one retry. Compare A (rules/ML), B (+graph), and C (+RAG/orchestration) on the same held-out set. The current C detection metrics reuse B; independently score explanation traceability and citation accuracy.

**Exercise:** Remove evidence from a case and observe critic output; verify report still requires human review.

## 5. Module E — Sathish: LangGraph orchestration

**Read:** `fraudshield/schemas.py`, `orchestration/workflow.py`, `pipeline.py`.

`Case` is a Pydantic shared contract. `State` carries `case`, `df`, and `detector`. Each node copies/updates `Case`; the graph goes Detection → Supervisor → Graph → Evidence → Risk → Critic → Report, or Critic → Retry → Graph (once).

**Exercise:** Add logging at each node showing `case_id`, signal count, evidence count and retry number. Draw the state graph. Inject empty RAG results and ensure bounded retry terminates. Note: this Supervisor is a deterministic orchestration stage, not an LLM decision-maker.

## 6. Module F — Aaryan: dashboard, persistence and reports

**Read:** `app.py`, `reporting_ui/storage.py`, `report.py`.

Run `streamlit run app.py`. Verify flagged transaction table, network graph, evidence references, uncertainty, human-review status, PDF output and SQLite case storage. Never include customer PII in a public demo.

## 7. Test dataset catalog

`test_data/fraud_scenarios_labeled.csv`: 19 hand-authored records, with known truth labels.

- TX101–TX104: rapid pass-through (four transfers, decreasing amounts, 4-minute gaps)
- TX201–TX203: circular flow (three transfers forming a directed cycle)
- TX301–TX304: unusual spike (four high-value payments from H100)
- TX401–TX403: legitimate payroll lookalike (large values but normal)
- TX501–TX505: ordinary small payments (normal)

`test_data/fraud_scenarios_unlabeled.csv`: same 19 rows without labels/scenario IDs, useful as an inference input.

`generate_test_data.py`: creates approximately 10,060 transactions (10,000 background + 60 injected) and grouped train/test CSV files.

**Note:** The existing Streamlit app generates its own dataset; CSVs are supplied for experiments and are not yet wired to an upload widget. To run the ML detector on the 19-row test CSV, fit it first on the generated larger training set.

## 8. Suggested next enhancements

1. Time-respecting fund-flow graph paths and transfer amount tolerances.
2. Case-by-case RAG queries and passage-to-claim verification.
3. Explicit structured human-review decisions and audit trail.
4. Entity-disjoint held-out evaluation and per-scenario metrics.
5. Optional LLM investigator with JSON schema, timeouts, cost budgets and prompt-injection tests.

## 9. Completion checklist

- [ ] All tests pass
- [ ] Scenario and normal lookalike examples understood
- [ ] A/B/C evaluation executed and interpreted
- [ ] Agent routing and bounded retry demonstrated
- [ ] PDF report shows evidence and uncertainty
- [ ] All findings clearly require human review
