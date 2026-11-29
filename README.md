
# FraudShield AI

An explainable multi-agent framework for financial fraud detection, graph
intelligence and RAG-assisted investigation — IIT Roorkee Agentic AI Capstone.

**Status: academic prototype.** It flags *suspicious* activity for *human*
review. It does not declare guilt and never blocks payments.

## Architecture

```
src/fraudshield/
├── core/            configuration (pydantic-settings), logging, exceptions,
│                    shared Pydantic case-state models
├── data/            synthetic dataset generator (10k tx / 500 accounts,
│                    injected scenarios + legitimate look-alikes)
├── features/        behavioral + multi-hop graph feature engineering
├── agents/          Detection · Graph · GraphIntelligence (trained model) ·
│                    RAG Evidence · Risk · Critic · Report
│   └── orchestration/  Supervisor (builtin state machine + LangGraph backend)
├── services/        InvestigationService facade (CLI + UI share one path),
│                    health_check() for ops/deployment
├── evaluation/      System A vs B vs C evaluation engine
└── ui/              Streamlit dashboard: theme, components, 10 screens
```

The installable package lives under `src/` (standard src layout). Install with
`pip install -e .` (add `.[all]` for the full stack). Run the dashboard with
`python -m streamlit run src/fraudshield/app.py` (or the legacy wrapper:
`python -m streamlit run app.py`).

Pipeline:

```
1 Synthetic data (data/)              → 10k tx / 500 accounts
2 Fraud Detection Agent (agents/)     → rules + scikit-learn → flags, scores
3 Supervisor (agents/orchestration/)  → routes cases, bounded Critic loop
4 Graph Agent                         → NetworkX paths, cycles, components
5 Evidence/RAG Agent                  → cited typology & guidance passages
6 Risk Agent                          → explainable priority indicators
7 Critic Agent                        → gaps, contradictions, citation check
8 Report Agent                        → human-reviewable case report (md)
```

All agents exchange a structured Pydantic `CaseState`. Optional LangGraph,
FAISS and OpenRouter-LLM backends are used when installed; the project runs
fully offline with built-in fallbacks.

Legacy import paths (`fraudshield.supervisor`, `fraudshield.rag`, …) still
work via shim modules, but new code should import from the subpackages above.

## Get started locally

### Requirements

- Python 3.10 or newer
- Git
- Internet access for the initial package installation

The sample transaction data and knowledge-base documents are already included.
The app runs locally and offline after installation; an LLM API key is not
required.

### 1. Clone the repository

```bash
git clone https://github.com/devankitpandey/IITR-Group-14-Multi-Agent-Financial-Fraud-Investigation-Graph.git
cd IITR-Group-14-Multi-Agent-Financial-Fraud-Investigation-Graph
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents environment activation, allow scripts for this terminal
only with `Set-ExecutionPolicy -Scope Process Bypass`, then activate again.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install the app

Install the dashboard and the recommended orchestration and retrieval
backends:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[all]"
```

To also enable optional XGBoost classifier comparisons (SHAP explanations are
included in the dashboard dependencies):

```bash
python -m pip install -e ".[research]"
```

If FAISS is unavailable for your platform, the app automatically uses its
built-in TF-IDF retrieval fallback. The core app does not need external model
downloads or credentials.

### 4. Launch the dashboard

```bash
python -m streamlit run src/fraudshield/app.py
```

Open the **Local URL** printed in the terminal (usually
<http://localhost:8501>). Keep the terminal open while using the app; press
`Ctrl+C` there to stop it.

### 5. Optional: check setup and run a sample investigation

Run these commands from the repository root with the virtual environment
activated:

```bash
python scripts/health_check.py
python scripts/run_case.py --case 7
python -m pip install -e ".[dev]"
python -m pytest tests/ -q
```

Run the evaluation tools when needed:

```bash
python scripts/run_evaluation.py
python scripts/run_model_comparison.py
python scripts/run_rag_evaluation.py
```

Generated reports and monitoring snapshots are written to `reports/` and are
excluded from Git. To regenerate the included synthetic dataset,
`python scripts/generate_data.py` replaces the existing transaction data.

### Optional local configuration

Copy `.env.example` to `.env` if you want to configure the app. Defaults are
suitable for local offline use. An OpenRouter-compatible API key is optional;
never commit a real `.env` file or API key.

**PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

See `.env.example` for supported settings, including the orchestrator
selection (`auto`, `langgraph`, or `builtin`).

## Configuration

All settings live in `src/fraudshield/core/config.py` (`Settings`, pydantic-settings)
and can be overridden by environment variables or a `.env` file — see
`.env.example`. Key variables: `OPENROUTER_API_KEY`, `FRAUDSHIELD_MODEL`,
`FRAUDSHIELD_ORCHESTRATOR` (`auto`/`langgraph`/`builtin`), `FRAUDSHIELD_LOG_LEVEL`.

Health/ops: `fraudshield.services.health.health_check()` reports Python,
dependency availability, orchestrator selection, RAG backend and knowledge-base
coverage, dataset presence and evaluation-report freshness. It never raises, so
it is safe for a deployment probe. `scripts/health_check.py` writes a timestamped
JSONL snapshot to `reports/monitoring.jsonl`; schedule it with the deployment's
task scheduler to build a simple operational history.

## Research extensions

- **Feature engineering:** temporal hour encodings, log amount, weekday/weekend,
  account velocity and distinct counterparties. Rolling features use prior
  transactions only. See `src/fraudshield/features/engineering.py`.
- **Classifier comparison:** `scripts/run_model_comparison.py` evaluates
  Logistic Regression, Random Forest and XGBoost on the same dev/holdout split,
  engineered features and fixed 0.50 threshold. It reports precision, recall,
  F1, ROC-AUC, average precision, runtime and leading features in
  `reports/model_comparison.json`. XGBoost is clearly marked unavailable if
  the optional package is not installed; it is never replaced by another model.
- **SHAP:** the Transaction Monitoring screen explains a selected
  transaction's supervised tree-model log-odds. SHAP is included in the
  Streamlit deployment dependencies. This does not explain the Isolation
  Forest contribution or make a causal claim.
- **RAG evaluation:** `scripts/run_rag_evaluation.py` uses labeled local queries
  to report Recall@k, Precision@k, MRR and hit rate. Reference-claim coverage is
  a transparent lexical faithfulness proxy, not an LLM judge. The Knowledge Base
  screen runs the same benchmark interactively and writes
  `reports/rag_quality.json`.
- **Agent tracing:** each investigation records agent name, completion/failure,
  elapsed milliseconds and a short output summary in the case state and workflow
  screen. Exceptions are recorded and re-raised.
- **Prompt-injection boundary:** retrieved passages remain untrusted evidence.
  `format_untrusted_evidence()` encodes them as base64 JSON between explicit
  boundaries so passage text cannot forge the delimiters. The current workflow
  is offline and does not send retrieved content to an LLM.

## Testing

```bash
python -m pytest tests/ -q
```

- `tests/unit/` — features, detection, agents, config, health
- `tests/integration/` — end-to-end investigation via the service layer
- `tests/smoke/` — dataset shape, full pipeline, KB index

## FAISS setup and use

The FAISS backend is included in `requirements.txt` as `faiss-cpu`. At startup,
`RAGAgent` automatically selects FAISS when `faiss` can be imported; otherwise,
it uses the built-in TF-IDF similarity-search fallback. No API key or external
vector database is required. The current FAISS index uses the project's
TF-IDF vectors and exact inner-product search over normalized vectors; it
does not download or generate embedding models.

On Windows, run these commands from the project root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import faiss; print('FAISS installed:', faiss.__version__)"
streamlit run fraudshield\app.py
```

If PowerShell blocks virtual-environment activation, either allow scripts for
the current user or use the environment's Python directly:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

To confirm which backend is selected and try a retrieval without launching the
dashboard:

```powershell
python -c "from fraudshield.agents.rag import RAGAgent; rag=RAGAgent('data/knowledge_base'); print(rag.index_stats()); print(rag.retrieve(['rapid pass-through layering indicators'], k=3))"
```

The statistics should show `"backend": "faiss"` and a non-zero document count.
The dashboard also displays the selected backend in the sidebar and on the
Fraud Knowledge Base (RAG) screen. After installing or changing dependencies,
restart the Streamlit process so its Python environment and cached RAG agent
are reloaded. If FAISS installation is unavailable on a platform, the app
continues to work with TF-IDF; install `faiss-cpu` into the same environment
used to run Streamlit to enable FAISS.

## Evaluation design (from proposal)

| System | Includes | Tests |
|---|---|---|
| A: Transaction-only baseline | rules / scikit-learn | precision, recall, F1, FPR |
| B: Baseline + graph | A + NetworkX | incremental detection of linked patterns |
| C: FraudShield AI | B + RAG + multi-agent investigation | evidence completeness, citation correctness, time, cost |

All systems are tested on the same held-out labeled scenarios with
entity-level splits to prevent leakage.

## Dashboard screens

The Streamlit app has ten investigation screens (Executive Dashboard,
Transaction Monitoring, Graph Intelligence, Multi-Agent Workflow, Fraud
Knowledge Base, Risk & Explainability, Critic & Evidence Validation,
Investigation Report, Model Performance, Investigator Review), implemented as
one module each under `src/fraudshield/ui/screens/` on a shared theme
(`src/fraudshield/ui/theme.py`, `src/fraudshield/ui/components.py`).

## Controls

Synthetic data only · no payment blocking · human review for consequential
decisions · bounded retries/timeouts · structured output validation ·
retrieved documents treated as untrusted evidence, not instructions.
