# FraudShield AI — Next Steps

> Status review and roadmap as of **2026-11-22**. It covers (A) where the project stands, (B) the data → model work that comes next, and (C) what the **UI** and the **agent/graph flow** need to become a production-grade enterprise system.
> Every finding cites `file:line` so it can be turned into a ticket.

---

## 0. TL;DR

| # | Priority | Work item | Why now |
|---|---|---|---|
| 1 | P0 | Fix the 4 correctness bugs in §3.1 (shared threshold, synthetic-only tx-ID regex, fake review queue, graph built from flagged edges only) | They give wrong results today and block real data |
| 2 | P0 | `01_eda_amlworld.ipynb` (✅) → `02_sample_split_features.ipynb` (✅) → `datasets/processed/` (✅) | Real data is cleaned but unused |
| 3 | P0 | Dataset adapter so agents use the canonical schema (`src_acct`, `dst_acct`, `ts`, `amount_base`) | App only understands the synthetic CSV |
| 4 | P1 | Re-run System A/B/C comparison on the real split | This is the capstone's main result |
| 5 | P1 | Rebuild the graph agent (§4) and harden the orchestration (§5) | Detection quality and safe concurrency |
| 6 | P2 | API-first split: FastAPI + worker + Postgres/Neo4j; Streamlit as a thin client (§6, §7) | Enterprise deployment |
| 7 | P2 | Security, audit, observability, MLOps (§8–§10) | Production readiness |

---

## 1. Current State

### 1.1 What exists

| Area | State | Location |
|---|---|---|
| Agents | Detection, Graph, RAG, Risk, Critic, Report, Supervisor (builtin + LangGraph) | `fraudshield/agents/` |
| Shared state | Pydantic `CaseState` | `fraudshield/core/state.py` |
| UI | Streamlit, 10 screens, custom theme | `fraudshield/ui/` |
| Evaluation | System A/B/C runner, model comparison, RAG quality | `fraudshield/evaluation/`, `scripts/` |
| Tests | unit / integration / smoke | `tests/` |
| Synthetic data | ~74k tx, columns `tx_id, sender, receiver, amount, timestamp, scenario, split` | `data/transactions.csv` |
| Real data (Raw → Interim) | AMLworld HI-Small 5.08M, SAML-D 9.50M, PaySim 6.36M rows in canonical Parquet, reject rate < 0.001% | `notebooks/00_data_init_preprocessing.ipynb`, `datasets/interim/`, `datasets/manifests/` |
| Plan documents | BRD / FSD / TSD, Architecture, Data, Design, Phases, Rules, Memory | `BRD/`, `FSD/`, `TSD/`, `Docs/` |

### 1.2 Gaps

1. **Real data and app are disconnected.** `services/investigation.py:21` loads only `transactions.csv`.
2. **Data pipeline stages 3–7** (EDA, sampling, injection, features, split) of `Docs/Data.md` are not built.
3. **Docs and code describe different systems.** The docs plan Postgres/pgvector, Neo4j, Redis, LightGBM + SHAP, FastAPI and Docker. The code is a single Streamlit process with scikit-learn, NetworkX and CSV files. `Docs/Memory.md` still says "Phase 0".
4. **Three copies of the code:** `fraudshield/`, legacy `fraudshield_ai/`, and the top-level shims (`fraudshield/rag.py`, `fraudshield/supervisor.py`, …).

---

## 2. Data → Model Track (P0)

### Step 2.1 — `notebooks/01_eda_amlworld.ipynb` ✅ done for AMLworld (2026-11-22)
**Outputs:** `Docs/data/amlworld_card.md`, 8 charts in `Docs/data/eda/amlworld/`, and
`datasets/manifests/eda_amlworld_<run>.json` (thresholds for step 2.2).
**Results that change the plan:**
- Split by **row count**, not calendar time. Activity after 2022-09-10 is a sparse tail that is ~60% laundering.
  Cut-offs: train < 2022-09-07 09:25 UTC ≤ val < 2022-09-08 21:46 UTC ≤ test. 173 suspicious accounts appear in both
  train and test and must be excluded from test scoring.
- Strong signals: ACH channel (7.4× lift), amount (median 6.5× larger), fan-in per day, account activity, hour.
- Weak in AMLworld: dwell time (suspicious median 18 h vs normal 13 h), structuring, round amounts.
- Thresholds: burst 7 tx/h, fan-out 6/day, fan-in 5/day; injected pass-through scenarios keep the 1–24 h rule.
- **Still to do:** the same notebook for SAML-D (`DATASET = "samld"` → save as `01_eda_samld.ipynb`).

Original plan for this step:
Read `datasets/interim/*_canonical.parquet` with Polars (lazy; never load 9.5M rows into pandas).
- Profile: rows, accounts, time span, % suspicious transactions and accounts, cardinality of banks, currencies and channels (`Docs/Data.md` §5.1).
- Distributions: `amount_base` (log scale), suspicious vs normal by channel and currency, round amounts, near-threshold amounts.
- Time patterns: hourly and weekday activity, inter-arrival time, dwell time for suspicious accounts.
- Network: degree distribution, connected-component sizes, cycle counts by length, and typology coverage from `HI-Small_Patterns.txt`.
- Leakage checks: confirm no column (e.g. PaySim balance columns, `scenario_id`) predicts the label trivially.
- **Output:** `docs/data/data_card.md`, PNG charts in `docs/data/eda/`, and a summary JSON in `datasets/manifests/`.

### Step 2.2 — `notebooks/02_sample_split_features.ipynb` ✅ done for AMLworld (2026-11-23)
**Outputs:** `datasets/processed/amlworld/{train,val,test}.parquet` (30,372 / 6,274 / 6,386 rows), `feature_list.json`
(67 features: 12 transaction, 43 behaviour, 12 graph), `datasets/manifests/processed_amlworld_<run>.json`.
**Results and decisions:**
- Sample: 100 suspicious + 900 normal seeds → 5,000 accounts, 41,247 transactions, 1.97% suspicious (19× the full
  data; 300 + 700 seeds gave ~45×). Precision measured on this sample is optimistic.
- 206 planted scenarios (pass-through, cycle, spike + payroll / marketplace / refund look-alikes) with disjoint
  account pools per split.
- Not scored in val/test (`eval_exclude`, `exclude_reason`): accounts already suspicious in train, and the sparse tail
  after 2022-09-10 18:30 UTC. This removes 55% of val and 42% of test laundering rows.
- Checks pass: brute-force point-in-time check (0 mismatches), train/scored-test suspicious overlap = 0, no single
  feature AUC ≥ 0.98 (best `new_counterparty` 0.86). Two runs produce identical files.
- `in/out_degree_7d` are computed "as of the previous day" (Data.md §8.3); window counts use exact running totals.

Original plan for this step:
1. **Sample** AMLworld by account neighbourhood: pick suspicious seed accounts plus a matched number of normal seeds, expand 2 hops, and keep 10k–50k tx and 500–2k accounts for development. Keep the full HI-Small dataset for training runs.
2. **Inject** scenarios and look-alikes as in `Docs/Data.md` §7: pass-through, circular, spike, payroll, marketplace payout and refunds, all with `source_dataset="injected"`.
3. **Features** per §8: transaction features, rolling account-behaviour windows (1 h / 24 h / 7 d / 30 d), and graph features computed **only from data before each cut-off**.
4. **Split**: by time (70 / 15 / 15) with suspicious accounts kept in a single split.
5. **Write** `datasets/processed/{train,val,test}.parquet`, a `feature_list.json` and a manifest (seed, code commit, file hashes).

### Step 2.3 — Dataset adapter — ✅ done (2026-11-23, commit `4052f7e`)
**How to use:** `FRAUDSHIELD_DATA_SOURCE=processed` (default stays `synthetic`), then `streamlit run fraudshield/app.py`,
`python scripts/run_case.py` or `python scripts/run_evaluation.py`.
**Done:**
- `fraudshield/data/sources.py`: `SyntheticCsvSource` and `ProcessedParquetSource`, `get_source()`, `validate_frame()`.
  Every source returns canonical columns **plus** the old names as aliases (`sender`, `receiver`, `amount` = INR,
  `timestamp`, `scenario`, `split` = dev/val/holdout). Agents run unchanged. The planned full rename (148
  references in 30 files) was deliberately not done.
- Look-alikes keep their name in `typology` but have `scenario = "normal"`; `eval_exclude` rows are kept as context
  but skipped in the evaluation runner and the UI metric tiles.
- Fixed bug **B2** (critic only recognised `TX12345` IDs). Fixed a latent label/feature misalignment in the detector,
  evaluation runner and model comparison (`engineer()` re-sorts rows; same-minute timestamps could shift labels).
- UI shows ₹ with Indian grouping (`core/formatting.py`) and the active data source in the footer.
- Tests: 40 pass (11 new), including an end-to-end case on the real processed data. The app renders all workspaces
  on both sources (Streamlit headless test).
**Finding → next step 2.3b:** the app's built-in detector (scikit-learn GBM retrained at start-up on ~15
synthetic-era features) reaches only **38 % recall** on the processed holdout, vs **93 %** for the notebook 03
LightGBM model. Next: when `data_source=processed`, load `datasets/models/amlworld/lgbm_ml_graph.txt` and score
with the 67 precomputed features and its saved threshold, instead of retraining in the UI (also fixes "model trained
inside the UI", §3.2).

Original plan for this step:
- Add `fraudshield/data/sources.py` with a `TransactionSource` protocol and `SyntheticSource` / `ProcessedParquetSource` implementations.
- Make the canonical schema the **internal** schema. Rename `sender→src_acct`, `receiver→dst_acct`, `timestamp→ts`, `amount→amount_base` in `TxFlag` (`core/state.py:10-17`) and in every agent, and keep a one-way adapter for the synthetic CSV.
- Add a setting `FRAUDSHIELD_DATA_SOURCE=synthetic|processed`.
- Show money in **INR (₹)** to match decision D-11. The UI currently formats USD (`ui/components.py` `usd_amount`, `ui/app.py:85,119`).

### Step 2.4 — Re-run the evaluation — 🟡 detection part done (`notebooks/03_train_evaluate.ipynb`, 2026-11-23)
**Done:** rules scorecard, Isolation Forest, LightGBM (B) and LightGBM + graph (C) on the same split, with a 1 %
alert budget fixed on validation. Model card: `ml/model_cards/amlworld_detection.md`; models in
`datasets/models/amlworld/`; test scores (input for the agents) in `datasets/processed/amlworld/test_scores.parquet`.

| Test (6,130 scored, 262 laundering) | PR-AUC | Recall | Precision |
|---|---|---|---|
| A · Rules | 0.21 | 20 % | 46 % |
| Anomaly | 0.03 | 0 % | 0 % |
| B · ML | 0.88 | 92 % | 79 % |
| C · ML + graph | 0.91 | 93 % | 76 % |

**Findings that change the plan:**
- **Shortcut:** first-time payee dominates (99 % of laundering vs 26 % of normal). Without it, PR-AUC is 0.74, and
  false alarms on innocent look-alikes drop from 39 % to 14 %. Payroll and refunds are flagged 57–90 % of the time
  by C, so the **agents must check first-payment alarms for a legitimate pattern** before they reach an analyst.
- The graph's gain (0.88 → 0.91) is within the error ranges on this small test set; confirm it on full data.
- Anomaly detection flags busy normal accounts. Don't use it as a detector on this data.
- Fixed in `02`: the entity rule excluded innocent look-alikes; now only laundering rows are excluded.

**Still to do:** +agents and single-prompt LLM rows (needs the dataset adapter, step 2.3); full-data re-run.

Original plan for this step:
- Compare rules-only, +ML, +graph, +agents and a single-prompt LLM, all on the **same** test split.
- Metrics: PR-AUC, recall at FPR 1%, alert precision, linked-pattern recall, citation correctness and case time (p95).
- Publish a model card in `ml/model_cards/` and save the comparison table under `reports/evaluation/`.

---

## 3. Correctness Defects Found in Review (fix first)

### 3.1 P0 bugs

| # | File | Problem | Impact | Fix |
|---|---|---|---|---|
| B1 | `fraudshield/ui/app.py:116-117` | The threshold slider writes `sup.detector.threshold = thr` on an object shared through `st.cache_resource` | One user's slider changes the threshold for **every** session | Keep the threshold in `st.session_state` and pass it per request; never mutate cached objects |
| B2 | `fraudshield/agents/critic.py:23,26` | The critic finds claims with the regex `TX\d{5}` | Real tx IDs (`aml_<hash>`, `saml_…`, `pay_…`) never match, so every claim is marked "unsupported" and the critic loop always fails on real data | Claims should carry structured `evidence_ids: list[str]`; check them by set membership, not by regex |
| B3 | `fraudshield/ui/screens/review.py:17-36` | The Investigator Review queue makes up assignees, stages and statuses by hashing tx IDs | Shows invented workflow data as if it were real (a compliance risk) | Back the queue with a real case store (§6.2), or label it clearly as a mock |
| B4 | `fraudshield/agents/graph_intel.py:26-31` | The graph is built only from **flagged** transactions | Mule chains whose middle hops look normal are invisible, which defeats the point of graph analysis | Expand a time-bounded k-hop neighbourhood from **all** transactions (§4) |

### 3.2 P1 bugs and code smells

| File | Issue |
|---|---|
| `agents/graph_intel.py:30` | `nx.DiGraph` keeps one edge per account pair, so repeated transfers overwrite each other and amounts and counts are lost. Use `MultiDiGraph` or aggregate the edges. |
| `agents/graph_intel.py:68-75` | The "time-ordered" path does not require each hop to happen after the previous one. `ts_min` is the earliest outgoing edge, not the arrival time. Line 74 is dead code (overwritten on line 75). |
| `agents/graph_intel.py:44-55` | `find_cycle` returns only one cycle, ignores time order, and doesn't check how much money returns. The component finding is appended after the path loop and may duplicate the path findings. |
| `agents/graph_intel.py:31` | Uses `iterrows`, which is slow. Build edges with `nx.from_pandas_edgelist`. |
| `core/config.py:36` | `min_case_edges` is defined but never used (`graph_intel.py:38` hard-codes `< 2`). |
| `agents/orchestration/supervisor_langgraph.py:51,166-172` | The per-case `DataFrame`s live in the instance attribute `self._case_ctx`, so two concurrent investigations overwrite each other. |
| `supervisor.py` vs `supervisor_langgraph.py` | `RETRIEVAL_QUESTIONS`, `_questions_for` and the critic-fix logic are copied in both files. Extract a shared `policy.py`. |
| `supervisor.py:117-121` | When the critic says "missing alternative", the supervisor inserts **fixed, made-up** alternative explanations. That makes the critic pass without new evidence. Alternatives must come from data (recurrence, KYC profile, counterparty history) or be marked "not yet established". |
| `supervisor.py:89-133` | A re-investigation re-runs the same deterministic graph and RAG calls with the same inputs, so the retry cannot change the result. Retries should widen the scope (more hops, a longer window, different retrieval queries). |
| `supervisor.py:91` | The timeout is checked only between loop iterations, so a slow node can overrun. Add per-node timeouts. |
| `core/state.py:44,59` | `status` is a free string, and `label` (ground truth) sits inside the state the agents read, which risks label leakage. Use an enum, and move `label` to an evaluation-only wrapper. |
| `ui/screens/*.py` | Every screen imports `hashlib, json, os, numpy` without using them. `graph.py:17` imports the legacy shim `fraudshield.graph_intel`. |
| `ui/screens/graph.py:61-63` | Writes to the shared file `reports/_net.html`, so concurrent users overwrite each other. Render in memory with `net.generate_html()`. |
| `ui/screens/graph.py:22-25` | Recomputes graph findings in the UI with a different case scope from the supervisor, so the Graph screen and the report can disagree. Show `case.graph_findings` instead. |
| `ui/screens/workflow.py:41-49` | Every step is shown green whatever happened. Use the status from `case.agent_trace`. |
| `ui/app.py:98-109` | Shows "OPERATIONAL" and "SYSTEM READY" as fixed text. Bind it to `services/health.py`. |
| `ui/app.py:37-46` | The model is **trained inside the UI process** at startup. Load a versioned model artifact instead. |
| `ui/app.py:78` | Case options are capped at `flags[:200]` with no search or pagination. |

---

## 4. Graph Intelligence — Production Upgrade

### 4.1 Target graph design
```
(:Account {id, bank, kyc_risk, first_seen, mule_score, community_id})
(:Account)-[:SENT {tx_id, ts, amount_base, channel, currency}]->(:Account)
(:Case)-[:INVOLVES]->(:Account)   (:Case)-[:CITES]->(:Evidence)
```
- **Store:** Neo4j Community + GDS (decision D-06) for the persistent graph. Keep NetworkX for unit tests and the offline fallback behind a `GraphStore` interface (`get_neighbourhood(accts, t0, t1, hops)`, `upsert_edges(df)`).
- **Ingest:** a worker reads transaction events and writes edges in idempotent batches with `MERGE` on `tx_id`.

### 4.2 Detection algorithms (replace the heuristics in `graph_intel.py`)

| Pattern | Algorithm | Production rule |
|---|---|---|
| Pass-through / layering | Time-respecting path search: each hop has `ts_next > ts_prev` and `ts_next - ts_prev ≤ Δ`, and forwards 85–99% of the amount | Hops ≥ 3, kept-amount ratio, dwell time per hop |
| Circular flow | Bounded cycle enumeration (`nx.simple_cycles(G, length_bound=5)`, or Cypher variable-length paths) with time order and return ratio | Length 3–5, span ≤ 7 days, return 80–95% |
| Fan-in / fan-out | Count unique counterparties in a window, compared with the account's own history | Compare with the 30-day baseline, not a fixed number |
| Mule clusters | Louvain / Leiden communities, with community risk computed from **train labels only** | Recompute nightly with versioned snapshots |
| Centrality | PageRank, betweenness on a sample | Feeds into `mule_score` |
| Look-alike suppression | Recurring, fixed-amount, monthly schedule (payroll); settlement accounts (marketplace) | Produce `legitimate_signals`, which the Risk and Critic agents use for alternative explanations |

### 4.3 Graph agent contract
- Input: seed accounts, a time window, hop limit and edge budget (cap ~5k edges per case).
- Output: `GraphFinding` with `kind`, `accounts`, `edges` (tx IDs), `metrics` (`hops`, `retained_ratio`, `span_hours`, `total_amount_base`), `confidence`, `evidence_id`.
- Deterministic and covered by golden tests: one fixture per typology plus look-alikes that must **not** fire.
- Graph features used in the model are computed as of the previous day, so the graph doesn't leak future data.

### 4.4 Graph UI (screen 3)
- Show the graph **for the case** from `case.graph_findings`, not a recomputed copy.
- Draw paths and cycles in time order and colour each finding separately. Edge labels show amount, time and channel; hovering a node shows KYC, mule score and community.
- Add a time slider (replay the money flow), "expand 1 hop" on demand (server-side, with a budget), and pinning and annotating nodes for the report.
- Use `streamlit-agraph` or a Cytoscape.js component rendered in memory. Show a table view for accessibility and for graphs over ~300 nodes.
- Export a PNG or SVG snapshot that is linked into the report as evidence.

---

## 5. Agent Orchestration (Graph Flow) — Production Upgrade

### 5.1 Target LangGraph flow
```
   intake: load case + policy
     |
     v
   detection_context
     |
     +--------------------+--------------------+     <------------------------+
     v                    v                    v                              |
   graph_analysis       rag_retrieval        customer_context (KYC/history)   |
     |                    |                    |                              |
     +--------------------+--------------------+                              |
     v                                                                        |
   join                                                                       |
     |                                                                        |
     v                                                                        |
   risk_assessment                                                            |
     |                                                                        |
     v                                                                        |
   narrative [LLM] ........ every claim cites evidence_ids                    |
     |                                                                        |
     v                                                                        |
   critic: deterministic checks + [LLM] judge                                 |
     |                                                                        |
     +--- issues & budget left ---> replan: widen hops / window / queries ----+
     |
     v   approved, or budget exhausted
   report_draft
     |
     v
   interrupt(): human review [HUMAN] maker
     |
     v
   checker approval [HUMAN]
     |
     v
   finalise + audit + STR draft
```

### 5.2 Required changes

| Area | Change |
|---|---|
| **One implementation** | Make LangGraph the only orchestrator and keep the builtin one only as a test double. Move shared policy (questions, retry strategy) into `agents/orchestration/policy.py`. |
| **Stateless nodes** | Nodes get everything from state or injected services, never from `self._case_ctx`. State holds **references** (case ID, tx IDs, snapshot version), not DataFrames. |
| **Checkpointing** | Use the LangGraph Postgres checkpointer (`langgraph-checkpoint-postgres`), so cases survive restarts and can be resumed or replayed. |
| **Human-in-the-loop** | `interrupt()` before final reporting. Maker drafts and checker approves (non-negotiable #3). Store each decision with the user, time, reason and state version. |
| **Parallelism** | Run graph, RAG and customer context as parallel branches, then join. |
| **Meaningful retries** | A retry changes something (more hops, a longer window, different retrieval queries, a stricter evidence filter). Stop when nothing new is found. |
| **Budgets** | Per-node timeout, case wall-clock (p95 < 120 s target), LLM token budget (`max_llm_tokens_per_case` already exists in config but is not enforced), max retries. |
| **Evidence contract** | Each claim is `{text, evidence_ids[], source: code|llm}`. Numbers only come from code. The critic checks `evidence_ids ⊆ case.evidence ∪ case.flags ∪ case.graph_findings` (non-negotiable #2). |
| **LLM usage** | Only three LLM nodes (planner, narrative, critic) per D-04, through LiteLLM (D-05). Mask PII before prompts. Version prompts. Fall back to templates when the LLM is unavailable. |
| **Failure handling** | A node failure marks the trace `failed`, adds an uncertainty and continues with partial evidence. It never crashes the case. Retry transient errors with backoff. |
| **State schema** | `CaseStatus` enum, `schema_version`, `policy_version`, `model_version`, `kb_version`. Move `label` out of the agent state. |
| **Async execution** | The API queues `case.investigate`, a worker runs the graph, and the UI polls or streams progress. Nothing long-running happens inside Streamlit. |

### 5.3 Critic upgrade
- Deterministic checks: evidence IDs exist; every number in the narrative matches a value computed in code; alternative explanations are present for High-priority cases and **come from data**; no contradictions with graph findings.
- LLM-judge check (optional): is each claim supported by the cited excerpt? Score it, and count it as a major issue below a threshold.
- Red-team suite: prompt injection inside knowledge-base documents, wrong citations, invented account IDs.

---

## 6. UI — Production-Grade Enterprise Upgrade

### 6.1 Architecture
- **Streamlit becomes a thin client** over a FastAPI backend (D-10). No model training, no agent runs and no data loading in the UI process.
- Calls go through a typed API client (`fraudshield/ui/api_client.py`) with timeouts and error banners.
- **Per-session state only** in `st.session_state`. Cache only immutable, read-only data with a TTL.
- Long tasks (investigate, re-score) run as jobs. The UI shows progress from `/cases/{id}/events` (SSE or polling).

### 6.2 Case management (replace the fake review queue)
- Case lifecycle: `NEW → ASSIGNED → IN_REVIEW → PENDING_APPROVAL → CLOSED_{TRUE_POSITIVE|FALSE_POSITIVE|INCONCLUSIVE} / ESCALATED_STR`.
- Assignment, re-assignment, SLA timers, priority and deduplication (group alerts on the same accounts into one case).
- Maker-checker: the person who drafts a decision cannot approve it. Approval requires a reason code.
- Analyst feedback (disposition plus reason) goes back into labels and retraining (Phase 5).
- Everything is stored in Postgres with an append-only audit table.

### 6.3 Screen-by-screen improvements

| Screen | Now | Production target |
|---|---|---|
| 1 Executive Dashboard | KPIs from in-memory flags | KPIs from the API: alert volume, SLA breaches, false-positive rate, mean time to investigate, exposure in ₹, trends by typology and branch |
| 2 Transaction Monitoring | Table of flags, SHAP expander | Server-side paging, filtering and sorting; saved filters; bulk assign; reason codes; a SHAP waterfall per alert; links to the account's 360° view |
| 3 Graph Intelligence | Recomputed graph, shared HTML file | §4.4 |
| 4 Multi-Agent Workflow | Fixed green steps | Live run timeline from `agent_trace` with real status, durations, retries, tokens and cost; re-run with a different policy |
| 5 Knowledge Base | Retrieval demo | Document management (upload, version, re-index), citation preview, KB version shown on each case |
| 6 Risk & Explainability | Indicator list | Indicator → evidence links, contribution per feature, calibrated score bands, "why not higher or lower" |
| 7 Critic | Issue list | Check-by-check report linked to claims; reviewer can override with a justification (audited) |
| 8 Report | Markdown | Editable draft with tracked changes; PDF and JSON export; STR draft in FIU-IND format; signatures |
| 9 Model Performance | Static metrics | Model registry versions, drift (PSI) by feature, A/B or shadow comparison, threshold simulator (alerts vs recall) |
| 10 Investigator Review | Hash-generated mock | Real queue (§6.2) |
| **New** Account 360 | — | KYC profile, transaction history, counterparties, previous cases, mule score |
| **New** Admin | — | Users and roles, rules editor (edit → backtest → approve), thresholds, feature flags |
| **New** Audit | — | Searchable audit log; export for regulators |

### 6.4 UX, accessibility and quality
- Login through OIDC (`st.login`) with roles **Analyst / Senior Analyst / Approver / Admin / Auditor / Read-only**. Hide or disable actions by role.
- Mask PII by role: show the last 4 characters of account IDs unless the user is allowed to see more, and audit every "reveal".
- Format INR in the Indian style (₹12,34,567). Show times in IST alongside UTC.
- Meet WCAG 2.1 AA: contrast, keyboard navigation, text alternatives for graphs and charts. Never use colour alone for risk; add text labels.
- Escape all values in `unsafe_allow_html` blocks (`html.escape`). Prefer native components.
- Empty, loading and error states on every screen. No "OPERATIONAL" badge unless health checks pass.
- UI tests with Streamlit `AppTest` for each screen, plus Playwright end-to-end tests for login → assign → investigate → approve.
- Clean-up: remove unused imports from all screens, delete `fraudshield_ai/dashboard/app_bkp.py`, and keep design tokens in `ui/theme.py` only.

---

## 7. Platform Architecture (Target)

```
   Streamlit UI (OIDC login)
     |
     | REST
     v
   FastAPI  (/score  /cases  /reports) ---------> [DB] Postgres + pgvector
     |                                                 cases, audit, features,
     |                                                 KB vectors, checkpoints
     v
   [DB] Redis (cache + streams)
     |
     +------------------------------+
     v                              v
   Worker                         Graph ingest worker
   (LangGraph investigations)       |
     |      |       |               v
     |      |       +---------> [DB] Neo4j + GDS  <------ Scheduler
     |      |                                            (nightly graph jobs, retrain)
     |      +-----------------> [DB] Postgres + pgvector
     |
     +------------------------> [LLM] LiteLLM -> external provider

   FastAPI + Worker ----------> OpenTelemetry -> Langfuse / Prometheus / Grafana
```

- `/score` stays rules + ML only (non-negotiable #1), with a p99 target under 200 ms. Load the model from a registry at startup.
- Docker Compose for dev and pilot (D-01) with health checks, resource limits and `.env` secrets. Plan for K3s or Kubernetes later.
- Database migrations with Alembic. Version every schema.

---

## 8. Security & Compliance

- AuthN: OIDC. AuthZ: role-based access in the API (not only in the UI), plus row-level security per tenant or branch.
- PII: tokenise account IDs at ingest; mask with Presidio before any LLM call; never log raw PII.
- Secrets: never in the repo; use a vault or Docker secrets. Rotate the OpenRouter / LLM keys.
- Audit: append-only table for every view, decision, override, threshold change and export (who, what, when, before/after).
- Data retention policy and right-to-erasure handling; KB licence tracking.
- Security tests: dependency scanning (`pip-audit`), SAST (`bandit`), secret scanning, basic OWASP checks on the API, LLM prompt-injection red-team.
- Keep the system recommend-only (D-02): no automatic blocking or filing, and the UI wording says "suspicious, for review", never "fraud confirmed".

## 9. Observability & Reliability

- Structured JSON logs with `case_id` and `trace_id`; OpenTelemetry spans per agent node (extend `core/tracing.py`).
- Langfuse for LLM traces, prompts, cost and evaluation scores.
- Prometheus metrics: score latency, queue depth, case duration, critic approval rate, LLM errors. Grafana dashboards and alert rules.
- Backups with WAL archiving and a tested restore drill (Phase 4 exit criterion).
- Readiness and liveness endpoints built on `services/health.py`.

## 10. MLOps

- MLflow (or a simple file-based registry) for models: version, metrics, training-data manifest hash, approval status.
- Switch the detector to **LightGBM + SHAP** reason codes (`Docs/Phases.md` Phase 1) and calibrate the scores (isotonic regression).
- Drift monitoring (PSI per feature, alert rate). Retrain from analyst-labelled outcomes on a schedule, with a champion/challenger comparison in shadow mode.
- Version rules (`rules.yaml`) with backtests before approval.
- CI gate: the evaluation suite (golden cases, citation correctness at least 98%, no-regression on PR-AUC) must pass before merge.

## 11. Engineering Hygiene

- Archive `fraudshield_ai/` (move to an `archive/` branch or tag) and remove the top-level shims after one release.
- `pre-commit` with ruff, ruff-format, mypy (strict on `core/` and `agents/`) and nbstripout for notebooks.
- GitHub Actions: lint, type-check, tests with coverage of at least 80% on `agents/` and `core/`, and an evaluation smoke test on a small fixture.
- Update `Docs/Memory.md` (stage, decisions actually implemented) and `Docs/Phases.md` to match the code; add ADRs for any deviation (e.g. NetworkX kept as the offline fallback).
- Commit the notebooks with their outputs stripped; datasets stay ignored (already handled by `datasets/.gitignore`).

---

## 12. Suggested Sequence (Next 4 Weeks)

| Week | Deliverables | Exit check |
|---|---|---|
| 1 | Fix bugs B1–B4; `01_eda_amlworld.ipynb` (✅) + `01_eda_samld.ipynb`; data cards | EDA committed; tests green; critic passes on real tx IDs |
| 2 | `02_sample_split_features.ipynb`; `datasets/processed/`; dataset adapter; INR in the UI | App runs end-to-end on AMLworld sample |
| 3 | Graph agent rewrite (§4.2–4.3) with golden tests; LangGraph refactor (stateless, parallel, meaningful retries, `interrupt()`) | Linked-pattern recall improves on baseline; concurrency test passes |
| 4 | System comparison on real split; case store + real review queue; maker-checker; updated docs | Comparison table + model card published; demo flow login → assign → investigate → approve |

After the capstone, follow `Docs/Phases.md` Phases 4–5 (hardening, pilot) using §6–§10 above.
