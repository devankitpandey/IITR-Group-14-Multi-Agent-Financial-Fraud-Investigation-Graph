# Milestone 7.1 — Upload adapters for external synthetic research datasets

Milestone 7.1 **extends** the Milestone 7 upload workspace; it does not replace
Milestone 6.3's existing **Synthetic demonstration** mode and its 14 scenarios.

## Supported demonstration inputs

| Dataset | Sample provided | Recognition | Time resolution | Automatic time-window rules |
|---|---|---|---|---|
| PaySim | `Paysim_sample.xlsx` | `step`, `nameOrig`, `nameDest`, `amount`, `isFraud` | simulated hour | **Disabled**: cannot claim minute intervals |
| SAML-D | `SAML-D_sample.zip` (contains XLSX) | `Date`, `Time`, `Sender_account`, `Receiver_account` | seconds | Enabled on sampled records |
| IBM AMLworld | `IBMAML-HighSmall.zip` (transactions CSV) | `From Bank`, `Account`, `To Bank`, `Account.1`, `Amount Paid` | minutes | Enabled on sampled records |
| AMLSim | `AMLSim.zip` (multiple CSVs) | `TX_ID`, `SENDER_ACCOUNT_ID`, `RECEIVER_ACCOUNT_ID` | simulation tick (unknown unit) | **Disabled**: cannot infer real minutes |
| AMLworld HI-Small | `AMLWorld_HI-Small.zip` (Parquet) | IBM transaction schema, subject to file schema | inspect source | Enabled only if actual timestamp parses |
| FraudShield original | `fraudshield_ai/outputs/milestone5/` and synthetic test generator | canonical schema | real example timestamps | Existing synthetic mode unchanged |

**Not a fraud classifier**: the saved Isolation Forest and amount thresholds were trained on a different synthetic dataset. Scores on other research datasets are *exploratory*, not validated risk probabilities or proof of fraud. Reference labels never enter the model's feature vector. Different currencies and transaction types are not normalized in this preview.

## Run on Windows from `fraudshield_ai` root

```powershell
python -m pip install -r requirements.txt
python -m pytest -q tests/test_milestone7_adapters.py tests/test_milestone7_upload.py
python -m streamlit run fraudshield/dashboard/app.py
```

Open the Streamlit **Workspace** selector and choose:

- **Synthetic demonstration (M6.3)** for the unchanged baseline scenarios, or
- **Upload & live investigation (M7)** for an external dataset or ZIP.

For recognized formats, leave **Use recognized dataset adapter** checked. Click **Start multi-agent investigation**. The agent activity table reflects actual execution events. After reviewing the findings, use **Human verification** to record a reviewer decision and export the audit log.

## Resource and coverage limits

- Uploaded file/archive limit: **160 MB compressed/on disk** (Streamlit server config).
- Import at most **25,000 rows** from the selected transaction file. A warning is displayed for a partial import. Uploading a 1-million-row dataset does **not** analyze every row.
- The behavioral and graph investigation stage processes at most the **first 1,500 chronological imported transactions**; all other rows are not searched for those patterns.
- Self-transfers are excluded from graph-mode analysis and their count is reported. IBM sample data contain many self-transfers.
- ZIP reader chooses the transaction file over `accounts.csv` or `alerts.csv`; these companion files are **not joined** in this preview.
- For Parquet, `pyarrow` must be installed. This dependency is included in `requirements.txt`.
- Human review decisions are held in the current session only; export audit CSV before closing. Do not upload confidential financial data to public cloud hosting.

## What can and cannot be concluded

Supported: schema normalization, transaction-level ML screening, retrieved RAG guidance, structural account graph (with real counterparties), actual agent activity, case/transaction review, CSV exports, and original M6 demo.

Not established: end-to-end fraud accuracy on external datasets; currency-normalized thresholds; full-file AMLworld/PaySim scanning; verified temporal chains on PaySim/AMLSim; production security, persistence or multiuser approvals. Any missing functionality is reported explicitly rather than silently imputed.
