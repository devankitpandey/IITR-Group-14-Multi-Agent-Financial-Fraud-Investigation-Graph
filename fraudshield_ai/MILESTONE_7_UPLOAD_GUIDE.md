# Milestone 7 — Uploaded Data, Live Agent Activity and Human Verification

The existing **Milestone 6.3 synthetic demo** is preserved. A new **Upload & live investigation (M7)** workspace is available above the existing demo dashboard.

## Run from `fraudshield_ai/`

```powershell
python -m pip install -r requirements.txt
python -m pip install openpyxl
python -m fraudshield.fraud_ml.run  # only if outputs/fraud_ml/models/fraud_detector.joblib is missing
python -m streamlit run fraudshield/dashboard/app.py
python -m pytest -q tests/test_milestone7_upload.py
```

## Presentation steps

1. Select **Upload & live investigation (M7)**.
2. Choose a CSV or XLSX file, 30 MB maximum, with up to 100,000 rows.
3. Map `tx_id`, `amount`, and `timestamp`; optionally map `sender`, `receiver`, `label`.
4. Click **Start multi-agent investigation** and show the real stage table. It updates on each task's start and completion.
5. Inspect the tabs: overview, ML scores, graph and patterns, RAG, risk/critic, human review, exports.
6. In **Human verification**, select a candidate, record reviewer identity, a decision and justification; export the audit CSV from **Export**.

## Modes — important for the Kaggle dataset

The Kaggle screenshot identifies the file as `synthetic_fraud_dataset.csv` (not verified real transactions). The visible columns include `Transaction_ID`, `User_ID`, `Transaction_Amount` and `Timestamp`, but do **not** show a receiver/counterparty identifier. Verify all available columns after download.

- **Full-network mode** (both sender and receiver IDs): uses the existing saved, synthetic-trained Isolation Forest model, existing behavioral triage, NetworkX graph investigation, TF-IDF RAG guidance, risk scoring and independent critic. Graph/pattern exploration examines the first **1,500 timestamp-sorted rows** by default to bound the prototype's non-linear behavioral window search; if more rows exist the UI explicitly discloses the unsearched count. ML scoring covers all uploaded rows.
- **Transaction-only mode** (no receiver ID): fits a separate exploratory Isolation Forest using log amount, observed sender activity (when available) and time-of-day features. This is **not** the original production-calibrated ML model, and it **does not** fabricate a receiver, graph relationships or behavioral corroboration. The risk score is shown as *Unassessed*. Raw anomalies are queued for human review only.
- Provided fraud labels, when available, are **never included as model inputs**. They may be reported separately for illustrative evaluation; independent verification of ground truth is not assumed.

## Agent stage meaning

| Stage | Real activity shown |
| --- | --- |
| Validation | Input columns, type conversion, non-null and unique ID checks |
| ML anomaly | Existing model scores in full graph mode, or exploratory upload model otherwise |
| Behavior | 30-minute connected account-transfer rules when network data exists |
| NetworkX | Directed account paths and structural cycles, without invented edges |
| RAG | TF-IDF retrieval from local `fraudshield/rag_evidence/knowledge.json`; displays source IDs and relevance |
| Risk | Existing evidence-based heuristic, if graph-mode inputs are sufficient |
| Critic | Evidence gaps, corroboration limits and mandatory human review |
| Reporting | Candidate list, downloadable scored transactions and summary |

This is a **real sequential execution view**, not a fake animation. It shows Python module invocation results, not LLM token streams. The underlying M6.3 synthetic demo LangGraph workflow remains unmodified. The on-upload path orchestrates the *existing analytical modules* directly and does not claim to use LangGraph interrupt/resume or a separate live multi-agent scheduler. This distinction is essential for an accurate panel demonstration.

## Privacy and production limitations

**Do not upload customer-identifiable, confidential or regulated banking information to a public Community Cloud instance.** Use public synthetic or properly anonymized sample datasets. Upload processing occurs in the app process; results and review decisions are only retained in the Streamlit session and can be exported. No authentication, durable review database, regulatory notification, account blocking or human-review authorization workflow is implemented. Do not claim a human decision *proves* legal fraud; use *confirmed suspicious*, *cleared* or *escalated*.

Data from a source with different currencies, transaction types or populations must not be treated as calibrated by the synthetic thresholds or synthetic-trained model. This is an academic, exploratory system.
