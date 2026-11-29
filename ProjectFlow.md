# FraudShield AI — Project Flow

> A high-level map of the system: how data moves from raw files to an analyst's decision, **where trained data and
> models are used**, and **where (and only where) an external LLM is called**.
> Companion to `nextStep.md` (roadmap) and `Docs/Architecture.md` (detailed design). Last updated 2026-11-22.
> Diagrams are plain text, so they display in any editor (PyCharm, VS Code, GitHub) without plugins.

**Legend used in every diagram**

```
[DB]      data / storage
[MODEL]   trained model or trained artefact (built from labelled training data)
[LLM]     external LLM call (data leaves our network)
[HUMAN]   human decision
(plain)   deterministic code: rules, graph algorithms, retrieval
```

---

## 1. The Big Picture (three planes)

The system has three separate parts. Each has a different job and different rules about models and LLMs.

```
==============================================================================
 (1) OFFLINE : Data & Training            no LLM  |  PRODUCES the trained model
==============================================================================
   [DB] Raw datasets: AMLworld, SAML-D, PaySim
     |
     v
   00  Clean -> canonical schema
     |
     v
   01  EDA -> thresholds, split dates
     |
     v
   02  Sample, inject scenarios, features, train / val / test split
     |
     v
   [MODEL] Train + evaluate detection model ------> [DB] MODEL REGISTRY ...... (a)

   [DB] Knowledge base (FATF, FIU-IND, RBI) ------> [DB] RETRIEVAL INDEX ..... (b)


==============================================================================
 (2) ONLINE : Scoring, every transaction, < 200 ms    NO LLM  |  USES the model
==============================================================================
   Incoming transaction
     |
     v
   /score  =  rules  +  [MODEL] detection model   <........ loads (a)
     |
     v
   score >= threshold ? ---- no ----> score log only
     |
    yes
     v
   [DB] Alert -> Case


==============================================================================
 (3) INVESTIGATION : Agents, per case        [LLM] in 3 steps  |  READS scores
==============================================================================
   [DB] Case
     |
     v
   Multi-agent workflow: graph, RAG, risk, critic, report   <.... uses (b)
     |                   (details in section 4)
     v
   [HUMAN] Analyst review: maker -> checker
     |
     v
   Close / Escalate / STR draft
     |
     '....... analyst decisions become new labels -> back to step 02 (retrain)
```

| Plane | Runs | Uses trained model? | Calls external LLM? |
|---|---|---|---|
| (1) Offline: data & training | Notebooks / nightly jobs | **Produces** it | **Never** |
| (2) Online: scoring | Every transaction, < 200 ms | **Yes**: loads the detection model | **Never** (non-negotiable #1) |
| (3) Investigation: agents | Only for alerted cases | Yes: reads scores, SHAP reasons, graph features | **Yes, in exactly 3 steps** (section 4) |

---

## 2. Plane (1) — Data & Training Flow

```
   [DB] datasets/raw/                         original CSVs, never edited
     |
     |  notebook 00_data_init_preprocessing
     v
   [DB] datasets/interim/                     *_canonical.parquet
     |                                        *_account_labels.parquet
     |
     |  notebook 01_eda_amlworld  ----------> Docs/data/amlworld_card.md
     |                                        datasets/manifests/eda_amlworld_*.json  (thresholds)
     |                                                  |
     |  notebook 02_sample_split_features  <------------'  reads thresholds
     v
   [DB] datasets/processed/                   train.parquet | val.parquet | test.parquet
     |
     +-- train split ------> [MODEL] Fit rules + LightGBM + IsolationForest
     |                                  |
     +-- val split --------> [MODEL] Tune threshold, calibrate scores
     |                                  |
     +-- test split -------> [MODEL] Evaluate ONCE: PR-AUC, recall@FPR, System A/B/C
     |                                  |
     +-- train labels only -> [MODEL] Graph features: community risk, mule_score
                                        |
                                        v
                          [DB] MODEL REGISTRY
                               model + SHAP explainer + data manifest hash
```

**Rules for training data**
1. **Train split → fitting only.** Validation → threshold and calibration. Test → touched **once** for the final
   report.
2. **Split by row count in time order** (decided in `01_eda_amlworld`): train < 2022-09-07 09:25 UTC ≤ val <
   2022-09-08 21:46 UTC ≤ test.
3. **Entity-disjoint:** suspicious accounts seen in train are excluded from test scoring (173 in AMLworld).
4. **Graph features as of the previous day**; community risk uses **train labels only**.
5. **Never feed `typology`, `scenario_id` or `is_suspicious`** to a model (leakage scan, `01` step 6.2).
6. Every artefact records its data manifest hash, seed and code commit, so any score can be traced back.

---

## 3. Plane (2) — Online Scoring Flow

```
   Transaction event
     |
     v
   Validate -> canonical schema
     |
     v
   [DB] Feature store  (rolling windows, graph features)
     |
     +-----------------------------+
     |                             |
     v                             v
   Rules engine                [MODEL] Detection model   <--- from MODEL REGISTRY
   (rules.yaml)                    |
     |                             v
     |                         [MODEL] SHAP reason codes
     |                             |
     +--------------+--------------+
                    |
                    v
          Combine -> score + reasons
                    |
          score >= threshold ?
             |              |
            yes             no
             v              v
   [DB] Alert / Case    [DB] Score log

   *** NO LLM anywhere on this path ***
```

- **No LLM on this path.** It must be fast, cheap, deterministic and still work if every external service is down.
- **Rules-only fallback** (non-negotiable #5): if the model fails to load, rules still score and alerts still flow.

---

## 4. Plane (3) — Investigation Flow (agents, LLM touchpoints)

```
   [DB] Case opened from alert
     |
     v
   [LLM] 1. PLANNER ......... choose hops, time window, retrieval questions
     |
     +-----------------------+-----------------------+
     |                       |                       |      (run in parallel)
     v                       v                       v
   Graph agent             RAG agent               Context agent
   paths, cycles,          cited passages          KYC, account
   fan-in / fan-out        TF-IDF / FAISS /        history
   (NetworkX / Neo4j)      pgvector
     |                       |                       |
     +-----------------------+-----------------------+
     |
     v
   [MODEL] Risk agent ....... priority + indicators (uses model scores + SHAP)
     |
     v
   [LLM] 2. NARRATIVE ....... draft report; every claim cites an evidence_id
     |
     v
   Critic (code) ............ evidence IDs exist?  numbers match code?
     |
     v
   [LLM] 3. CRITIC JUDGE .... is each claim supported by its cited excerpt?
     |
     +---- issues found AND budget left ----> back to PLANNER (wider search)
     |
     v   approved, or retry / time budget used up
   Report draft
     |
     v
   [HUMAN] Maker ............ analyst edits the draft
     |
     v
   [HUMAN] Checker .......... approver signs (cannot be the same person)
     |
     v
   Close / Escalate / STR draft
```

---

## 5. Where Trained Data / Models Are Used

| # | Component | Artefact | Trained on | Used for | Today | Target |
|---|---|---|---|---|---|---|
| 1 | **Detection agent** (`agents/detection.py`) | GradientBoosting + IsolationForest | Synthetic `data/transactions.csv` (dev split) | Score every transaction (0.7 × GBM + 0.3 × IsoForest) | ⚠ **Trained at UI start-up** (`ui/app.py:37-46`), not saved | LightGBM + IsoForest trained in plane (1), loaded from the registry |
| 2 | **SHAP explainer** | Tree explainer for #1 | Same as #1 | Reason codes per alert (screen 2, risk agent) | Built on demand in UI | Saved with the model; reasons stored with each score |
| 3 | **Thresholds** | Flag threshold, burst, fan-in/out, pass-through window | EDA on the train period (`01_eda_*`) | Rules engine, alert cut-off, scenario injection | Hard-coded in `core/config.py` | Read from `manifests/eda_*.json` + validation tuning |
| 4 | **Graph features** | Community risk, `mule_score`, PageRank | Train-period graph + train labels | Model features + graph agent context | **Built**: `scripts/train_graph_model.py` trains `agents/graph_model.py` (GraphIntelligenceAgent) from the notebook-00 pickle → `models/graph_intel/` | Nightly job → feature store |
| 5 | **Retrieval index** | TF-IDF / FAISS vectors (not "trained" on labels) | Knowledge-base documents | RAG agent evidence | Built at start-up from `data/knowledge_base/` | Versioned index in pgvector; KB version stamped on each case |
| 6 | **Evaluation** | Metrics, model card | Test split only | System A/B/C comparison, CI gate | Synthetic data | Real processed split (`nextStep.md` §2.4) |
| 7 | **Feedback loop** | Analyst dispositions | Closed cases | New labels → retrain (champion/challenger) | — | Phase 5 |

**What is *not* trained on our data:** the external LLM. It is used as-is (zero-shot with prompts); we never
fine-tune it on transactions or labels.

---

## 6. Where the External LLM Is Called

**Today: nowhere.** `core/config.py:48-52` defines OpenRouter settings, but no code calls them. The report is a
deterministic template (`agents/report.py`), and retrieval is TF-IDF/FAISS. The whole system runs offline.

**Target: exactly three steps, all in plane (3)** (decision D-04, via LiteLLM D-05):

| LLM step | Input sent to the LLM | Output | Guardrails | Fallback if LLM is down |
|---|---|---|---|---|
| **[LLM] 1. Planner** | Masked case summary: typology hints, flag reasons, counts. No raw account IDs | Investigation plan: hops, window, retrieval questions | Output must match a JSON schema; values bounded by config | Fixed policy table (`RETRIEVAL_QUESTIONS` in the supervisor) |
| **[LLM] 2. Narrative** | Masked findings, risk indicators, evidence excerpts (wrapped by `format_untrusted_evidence`) | Report prose; each claim lists `evidence_ids` | Numbers are taken from code, never invented; claims without IDs are rejected | Current template report (`agents/report.py`) |
| **[LLM] 3. Critic judge** | One claim + its cited excerpt | Supported / not supported + reason | Runs **after** deterministic checks; can only add issues, never approve on its own | Deterministic critic only |

**Never send to an LLM**

| Never | Why |
|---|---|
| Anything on the `/score` path | Latency, cost, determinism (non-negotiable #1) |
| Raw PII: names, real account numbers, phone, PAN | Privacy; mask with Presidio / tokenise first (non-negotiable #4) |
| Ground-truth labels (`is_suspicious`, `typology`, `scenario_id`) | Leakage; the evaluation would be meaningless |
| Training or test datasets in bulk | Data protection; it is not needed |
| Final decisions | The LLM drafts; a human approves (non-negotiable #3, D-02) |

**Controls on every LLM call:** token budget per case (`max_llm_tokens_per_case`), timeout and retry with
backoff, versioned prompts, a Langfuse trace (prompt, response, cost), and retrieved text always treated as
**untrusted data** (prompt-injection defence).

---

## 7. End-to-End Example (one case)

```
 Step  What happens                                         Plane    Model?        LLM?
 ----  ---------------------------------------------------  -------  ------------  ----------------
  1    ACH transfer of Rs 11.8 lakh arrives                  (2)      -             -
  2    Features: fan-in today = 9 (threshold 5)              (2)      thresholds    -
  3    Rules + model score 0.91; SHAP: channel, amount       (2)      [MODEL]       -
  4    Score >= threshold -> alert -> case                   (2)->(3) -             -
  5    Planner: 2 hops, 72 h window, "fan-in mule" queries   (3)      -             [LLM] Planner
  6    Graph: 4-hop chain; RAG: 3 FIU-IND passages           (3)      graph feats   -
  7    Risk agent: High priority, 4 indicators               (3)      [MODEL]       -
  8    Narrative drafts report with cited evidence IDs       (3)      -             [LLM] Narrative
  9    Critic: IDs + numbers OK; judge confirms support      (3)      -             [LLM] Critic judge
 10    Analyst edits (maker), approver signs (checker)       (3)      -             -   [HUMAN]
 11    Decision saved as a new label for the next retrain    (3)->(1) feeds train   -
```

---

## 8. Current vs Target at a Glance

| Area | Current (code today) | Target |
|---|---|---|
| Training data | Synthetic CSV, ~74k rows | AMLworld (+ SAML-D) processed split |
| Model training | Inside the Streamlit process at start-up | Plane (1) job → model registry |
| Scoring | In the UI, in memory | FastAPI `/score`, model loaded from registry |
| LLM | Not used (config only) | 3 steps in plane (3), masked inputs, with fallbacks |
| Retrieval | TF-IDF / FAISS from local markdown | pgvector + full-text search, versioned KB |
| Graph | NetworkX on flagged edges only, plus a trained graph-intelligence model (`agents/graph_model.py`, artefact in `models/graph_intel/`) loaded by the Supervisor | Neo4j + GDS, time-respecting neighbourhood |
| Human review | Mock queue | Real case store with maker-checker and audit |

See `nextStep.md` for the step-by-step plan to get from the left column to the right.
