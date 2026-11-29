# FraudShield AI — IIT Roorkee Agentic AI Capstone

**Milestone 7.4 | Explainable multi-agent financial fraud investigation | Academic research prototype**

FraudShield AI combines transaction preprocessing, machine-learning anomaly screening, behavioral pattern detection, account-network investigation, retrieval-augmented evidence, risk assessment and human verification. It supports both the original synthetic demonstration and interactive investigation of uploaded public synthetic or appropriately anonymized datasets. Alerts are investigation candidates, not determinations of fraud or guilt.

## 1. Setup and execution

The official application is the `fraudshield_ai/` directory in the shared repository. The separate repository-level `fraudshield/` implementation is not the entry point for this release.

From inside `fraudshield_ai/`, create an environment and install dependencies:

```bash
python -m venv .venv
# Windows CMD: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run fraudshield/dashboard/app.py
```

**Important:** Do not launch `streamlit run app.py` for the latest dashboard. The root `app.py` is the legacy synthetic-only demonstration. No paid LLM API key is required for the default local workflow.

If the saved model or synthetic case artifacts are missing, generate them from the application directory:

```bash
python -m fraudshield.fraud_ml.run
python -m fraudshield.orchestration.run
python -m streamlit run fraudshield/dashboard/app.py
```

## 2. Application workspaces

| Workspace | Functionality |
|---|---|
| Synthetic demonstration (M6.3) | Review 14 pre-generated LangGraph case investigations, portfolio metrics, case comparisons, account graphs, evidence, risk and reports. |
| Upload & live investigation (M7) | Import data, inspect preprocessing, run actual investigation stages, examine ML scores and graph evidence, record human review and export results. |

The synthetic workspace reads saved artifacts under `outputs/milestone5/`; the upload workspace computes findings for the imported sample. The latter does not require regeneration of the synthetic case reports, but full-network scoring requires the saved model.

## 3. Supported datasets and input formats

CSV, XLSX, Parquet and ZIP uploads are supported. Recognized adapters include:

| Dataset | Recognition / mapping |
|---|---|
| PaySim | step, nameOrig, nameDest, amount |
| SAML-D | sender_account, receiver_account, is_laundering |
| IBM AMLWorld (including compatible HI-Small/compact extracts) | From Bank, To Bank, Amount Paid, Is Laundering and associated account columns |
| AMLSim | sender_account_id, receiver_account_id, tx_amount, timestamp |
| FraudShield canonical | sender, receiver, amount, timestamp; transaction ID and optional reference label |
| Custom dataset | Manual column mapping; transaction-only investigation when account endpoints are unavailable |

Recognition depends on actual column names, not the filename. ZIP ingestion selects a supported table rather than combining all archive members. Up to 25,000 rows are imported; archive size is limited to 160 MB. Partial imports are identified in the interface. Graph and behavioral analysis are bounded to 1,500 chronological rows for demo performance.

## 4. Architecture and investigation lifecycle

```mermaid
flowchart TD
    U[Streamlit dashboard] --> S[Synthetic workspace]
    U --> D[Upload workspace]
    S --> L[Saved LangGraph case artifacts]
    D --> P[Dataset recognition and canonical mapping]
    P --> V[Validation and preprocessing audit]
    V --> X[Rejected rows and reasons]
    V --> C[Accepted transactions]
    C --> M[ML anomaly screening]
    M --> G[Behavior and NetworkX graph where supported]
    G --> R[Local RAG evidence]
    R --> K[Risk assessment and critic]
    K --> H[Human verification and exports]
    L --> H
```

The offline synthetic investigation uses LangGraph orchestration, including critic routing and bounded retry. Uploaded-data investigation uses synchronous stage execution in `upload_workflow.py`, with actual stage status displayed in Streamlit; it is not a concurrent or LangGraph interrupt/resume workflow.

### Technology stack

| Layer | Technology |
|---|---|
| UI and charts | Streamlit, Plotly |
| Data processing | pandas, NumPy, openpyxl, PyArrow |
| ML | scikit-learn Isolation Forest, joblib |
| Graph intelligence | NetworkX |
| Evidence retrieval | Local TF-IDF; optional Chroma and sentence-transformer retrieval |
| Orchestration | LangGraph (synthetic); synchronous Python (upload) |
| Reporting and tests | CSV/JSON exports, ReportLab utilities, pytest |

## 5. Milestone 7.4 — preprocessing and EDA

Ankit Pandey's original notebook, `../notebooks/00_data_init_preprocessing.ipynb` (commit `8ef5b78`), is retained as an offline reference. Selected validation and audit ideas are integrated into the existing dataset adapters and dashboard; Streamlit does not execute the notebook.

For a recognized dataset, select **Use recognized dataset adapter**. Before starting investigation, the application displays:

- Raw input preview, detected schema and import coverage.
- Canonical mapping to `tx_id`, `sender`, `receiver`, `amount`, `timestamp` and optional binary `label`.
- Imported, accepted and excluded counts, missingness, currency and reference-label distributions where available.
- Rejection of missing/blank identifiers, missing or non-numeric amounts, non-positive or non-finite amounts, invalid timestamps and unsupported self-transfers.
- Original rejected records with exact reasons and one-based source data row numbers (excluding the header).
- Exact raw duplicate records, retained and flagged rather than automatically deleted; duplicate canonical IDs are made unique using row suffixes.
- Cleaned canonical transactions and downloadable rejected/cleaned CSVs and SHA-256 provenance audit JSON.

The audit reconciles imported rows = accepted rows + excluded rows. A warning appears when exclusions exceed 1%. Native currency amounts remain unchanged; no automatic FX conversion or new timezone assumptions are introduced. Dataset-specific timestamp interpretation is retained. Full row-level rejection auditing is available only for recognized adapters; all-invalid inputs stop with a validation error. AMLWorld pattern-file enrichment and the notebook's complete preprocessing pipeline are not ported.

## 6. Explainable ML, graph and evidence

Full-network mode uses the saved synthetic-trained detector, behavioral rules and NetworkX where both account endpoints are available. The saved-model detection cutoff is 0.65. Transaction-only mode fits an exploratory Isolation Forest to the uploaded sample and uses `predict() == -1` (negative decision function above zero); its displayed 0–1 score is not subject to the 0.65 cutoff.

The ML panel shows score distributions, screening decisions, screening reasons and behavioral corroboration. These explanations describe decision rules, not SHAP feature attribution or calibrated fraud probabilities. Reference labels are evaluation-only, never model inputs. Lack of corroboration outside the graph window is not evidence of legitimacy. Temporal patterns are suppressed when timestamp units are not verified.

Local TF-IDF retrieval provides source-linked demonstration guidance. `Retriever.search_chroma()` offers optional Chroma and sentence-transformer retrieval. The default reports are deterministic; no paid LLM is invoked. Knowledge passages are demonstration text, not verified regulatory guidance.

Risk and critic findings support the human review queue. Reviewers can record decisions and justifications and export scored transactions, explained screening, candidate queues, review audit CSV and investigation summary JSON. Review state is session-based, not a permanent authenticated audit database.

## 7. Team ownership — Milestone 7.4

Paths below are relative to `fraudshield_ai/`, except the sibling notebook path. This is a proposed maintenance allocation extending the original ownership table, not a claim of exclusive authorship.

| Member | Responsibility | Primary files / modules |
|---|---|---|
| Sathish | Architecture, orchestration, integration | `fraudshield/schemas.py`, `fraudshield/orchestration/`, `fraudshield/pipeline.py`, `fraudshield/dashboard/upload_workflow.py` |
| Ankit | EDA, preprocessing, feature engineering and fraud ML | `fraudshield/fraud_ml/`, `../notebooks/00_data_init_preprocessing.ipynb`, `fraudshield/dashboard/dataset_adapters.py` (shared), `fraudshield/dashboard/preprocessing_audit.py` (shared) |
| Prajwal | Graph intelligence and network visualization | `fraudshield/graph_intelligence/` |
| Kishore | RAG and evidence retrieval | `fraudshield/rag_evidence/` |
| Sivaranjani | Risk assessment, critic and evaluation | `fraudshield/risk_evaluation/`, `evaluate.py` |
| Aaryan | Dashboard, reporting and user interaction | `fraudshield/reporting_ui/`, `fraudshield/dashboard/app.py`, `upload_ui.py`, `analytics.py`, `data.py`, `screening_explain.py` (latter four under `fraudshield/dashboard/`), legacy `app.py` |

Sathish, Ankit and Aaryan share preprocessing/upload integration responsibilities. All members share regression and end-to-end testing. Ankit's original committed contribution is the notebook; integrated Python changes are shared work.

## 8. Integration contracts and repository layout

`Case` in `fraudshield/schemas.py` defines the original shared typed interface. Upload adapters return canonical dataframes and metadata; downstream investigation consumes normalized data and returns structured findings. Keep reference labels separate from features.

```text
repository/
  fraudshield_ai/
    fraudshield/
      fraud_ml/
      graph_intelligence/
      rag_evidence/
      risk_evaluation/
      orchestration/
      reporting_ui/
      dashboard/
        app.py
        dataset_adapters.py
        preprocessing_audit.py
        upload_workflow.py
        upload_ui.py
        screening_explain.py
    outputs/
    tests/
    requirements.txt
    README.md
    app.py                 # legacy entry point
  notebooks/
    00_data_init_preprocessing.ipynb
```

## 9. Testing and acceptance

```bash
python -m pytest -q
python -m pytest -q tests/test_preprocessing_audit.py tests/test_milestone7_adapters.py tests/test_milestone7_upload.py tests/test_milestone72_ml_explanation.py
```

For the separately supplied `FraudShield_preprocessing_test.csv`, choose the upload workspace and recognized adapter. Verify preprocessing before clicking **Start multi-agent investigation**.

| Expected result | Count |
|---|---:|
| Imported | 214 |
| Accepted | 206 |
| Rejected | 8 |
| Exact repeated raw rows after first occurrence (retained) | 2 |

Expected rejected IDs: BAD01 (missing sender), BAD02 (missing receiver), BAD03 (negative amount), BAD04 (zero amount), BAD05 (non-numeric amount), BAD06 (invalid timestamp), BAD07 (self-transfer), BAD08 (missing amount). Verify CSV exports, audit JSON, agent execution, ML charts, graph, RAG, risk, critic and review exports. Test each external dataset format separately and repeat the synthetic workspace regression. The fixture is controlled synthetic data, not live bank data. These are acceptance expectations, not a claim that every runtime test has passed.

## 10. Milestone history and supporting guides

| Milestone | Delivery |
|---|---|
| M1 | Synthetic data, features and fraud ML |
| M2–2.2 | NetworkX investigation, focused graphs and visual upgrades |
| M3 | RAG evidence retrieval |
| M4 | Risk and critic |
| M5–5.1 | LangGraph scenarios and behavioral corroboration |
| M6–6.3 | Streamlit, portfolio analytics, comparisons and visual styling |
| M7 | Upload and live investigation |
| M7.1 | Dataset adapters and expanded formats |
| M7.2 | Explainable ML screening |
| M7.3 | Preprocessing audit and provenance |
| M7.4 | Pre-agent validation, row-level rejection reasons and cleaned/rejected exports |

See [graph implementation](GRAPH_INTELLIGENCE_IMPLEMENTATION.md), [M6 dashboard](MILESTONE_6_STREAMLIT_README.md), [M7 upload](MILESTONE_7_UPLOAD_GUIDE.md), [M7.1 adapters](MILESTONE_7_1_DATASET_ADAPTER_GUIDE.md) and [M7.2 ML screening](MILESTONE_7_2_ML_SCREENING_GUIDE.md). Older guides describe historical releases; use this README for the current startup command.

## 11. Scope, limitations and release controls

- Academic demonstration only. Use public synthetic or approved anonymized data; no confidential banking records in public repositories or Community Cloud.
- No automatic freezes, payment blocking or adverse decisions. Human review is mandatory before operational reliance.
- No production authentication, multi-user isolation or durable review database. Local deployment is recommended.
- Scenario-level train/test grouping exists, but entity-disjoint splits are not guaranteed for background accounts. Cross-dataset model calibration and leakage controls require further work.
- Graph thresholds and behavioral rules are experimental; assess false positives and citation correctness manually. No performance uplift is asserted.
- Currency conversion, full notebook parity, manual-mapping row-level audit and uploaded-data LangGraph interrupt/resume remain future work.
- Work on separate branches, run tests and review changes before merging into `fraudshield-m6.3`. Preserve other contributors' repository files. Do not commit credentials, virtual environments, caches or large downloaded datasets. Review staged files before pushing; do not force-push.
- M7.4 full runtime acceptance and final GitHub release are not asserted by this document.
