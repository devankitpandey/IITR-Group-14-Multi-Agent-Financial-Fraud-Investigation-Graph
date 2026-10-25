# FraudShield AI — Architecture

> Production-ready fraud & AML platform built as a **modular Python monolith**: one codebase, four application containers and four infrastructure containers, deployed with Docker Compose.

## 1. Design Principles

| Principle | What it means in practice |
|---|---|
| **Simple by default** | One language (Python), one repo, one deploy unit; add infrastructure only when a scaling trigger is hit (§10) |
| **Two speeds** | Scoring is synchronous and fast (no LLM); investigation is asynchronous and runs in workers |
| **Deterministic core, agentic edge** | Rules, features, graph math and risk scores are code; the LLM only plans, writes and critiques |
| **Evidence-first** | Every finding carries an `evidence_id` (transaction, graph path, document section, KYC field) |
| **Human in control** | The system recommends; analysts and MLROs decide, with maker-checker on consequential actions |
| **Postgres as the hub** | Transactions, features, cases, vectors, agent checkpoints and audit live in one database |
| **Fail safe** | Model or graph unavailable → rules-only scoring; LLM unavailable → manual case file |
| **Private by design** | PII tokenised at ingestion and masked before any LLM call |

## 2. System Overview

```mermaid
flowchart LR
    SRC[Bank / PSP systems<br/>REST or CSV/SFTP] --> API
    subgraph App [FraudShield (Python)]
      API[api<br/>FastAPI: ingest + score + cases]
      W[worker<br/>graph jobs + LangGraph investigations]
      UI[ui<br/>Streamlit]
    end
    API --> PG[(Postgres + pgvector)]
    API --> RD[(Redis<br/>cache + streams)]
    RD --> W
    W --> PG
    W --> NEO[(Neo4j Community)]
    W --> LLM[LLM provider<br/>via LiteLLM]
    UI --> API
    W --> LF[Langfuse]
```

## 3. Containers

| Container | Role |
|---|---|
| `api` | FastAPI: `/ingest`, `/score`, `/cases`, `/reports`; rules + ML inference |
| `worker` | Consumes Redis Streams: feature updates, graph upserts, nightly graph jobs, case investigations |
| `ui` | Streamlit multipage app; talks to `api` only (never DB directly) |
| `scheduler` | APScheduler/cron: nightly graph analytics, retrain checks, retention |
| `postgres` | Transactions, features, cases, audit, vectors (pgvector), LangGraph checkpoints |
| `redis` | Feature cache, streams/queues, rate-limit |
| `neo4j` | Account/entity graph |
| `langfuse` | LLM traces & evals (self-hosted) |

## 4. Request Flows

### Scoring (sync, p99 < 200 ms)

```
POST /score → validate (Pydantic) → features (Redis, fallback PG)
           → rules (YAML) + LightGBM (ONNX/joblib) + cached graph score
           → decision + reason_codes → write tx + score → XADD tx.scored
```
If model/graph unavailable → rules-only, `degraded=true`.

### Investigation (async, p95 < 120 s)

```
alert → case created (dedup/group) → XADD case.investigate
worker → LangGraph run → interrupt() for human review
UI action → API → resume graph → report / STR draft
```

## 5. Agent Workflow (LangGraph)

```mermaid
flowchart TD
    S[case] --> P[Planner · LLM]
    P --> T[Tools: tx_history · graph_paths · kyc · typology_search]
    T --> E[Evidence assembler · code]
    E --> R[Risk scorecard · code + SHAP]
    R --> N[Narrative · LLM structured]
    N --> C[Critic · rules + LLM]
    C -->|gaps & retries<2| P
    C -->|ok| H[Human review · interrupt]
    H --> O[Report / STR draft]
```

LLM nodes: **3** (Planner, Narrative, Critic). Everything else is code.

```python
graph = StateGraph(CaseState)
graph.add_node("plan", plan); graph.add_node("tools", run_tools)
graph.add_node("evidence", assemble); graph.add_node("risk", score_risk)
graph.add_node("narrate", narrate); graph.add_node("critic", critic)
graph.add_node("review", human_review)        # calls interrupt()
graph.add_edge(START, "plan"); graph.add_edge("plan", "tools")
graph.add_edge("tools", "evidence"); graph.add_edge("evidence", "risk")
graph.add_edge("risk", "narrate"); graph.add_edge("narrate", "critic")
graph.add_conditional_edges("critic", after_critic, {"plan": "plan", "review": "review"})
app = graph.compile(checkpointer=PostgresSaver(conn))
```

## 6. Data Model (Postgres)

| Table | Key columns |
|---|---|
| `transactions` | tx_id, tenant_id, src_acct, dst_acct, amount, currency, ts, channel |
| `scores` | tx_id, score, decision, reason_codes[], model_ver, rules_ver, degraded |
| `account_features` | acct_id, window, txn_count, amt_sum, new_bene_ratio, updated_at |
| `alerts` / `cases` | case_id, status, priority, assignee, sla_due, tenant_id |
| `evidence` | evidence_id, case_id, kind(tx/path/doc/kyc), ref, payload |
| `reports` | case_id, version, json, status, maker, checker |
| `kb_chunks` | doc_id, section, text, embedding vector(1024), tsv |
| `audit_log` | id, ts, actor, action, entity, before, after, prev_hash, hash |

Row-level security on `tenant_id`. PII columns tokenised; lookup table encrypted (pgcrypto / KMS key).

## 7. Graph

- Nodes: `Account`, `Device`, `Phone`, `IP`; edges: `SENT {amt, ts, tx_id}`, `USES`
- Worker upserts edges from `tx.scored` stream
- Nightly: pass-through, cycles ≤ 5 hops (time-respecting), fan-in/out, Louvain (Neo4j GDS Community) → `mule_score` → Redis
- Case-time: k-hop subgraph (≤ 200 nodes) → NetworkX for path logic + Streamlit viz

## 8. Folder Structure

```
fraudshield/
├── docker-compose.yml
├── pyproject.toml                # uv
├── .env.example
├── configs/  settings.yaml  rules.yaml  prompts/*.md
├── src/fraudshield/
│   ├── core/        config.py  schemas.py  security.py  audit.py  logging.py
│   ├── ingest/      api.py  validators.py  adapters/ (csv, rest)
│   ├── scoring/     rules.py  model.py  features.py  service.py
│   ├── graph/       neo4j_repo.py  patterns.py  jobs.py
│   ├── cases/       service.py  grouping.py  sla.py
│   ├── agents/      state.py  graph.py  nodes/  tools/
│   ├── rag/         ingest.py  search.py
│   ├── llm/         client.py (LiteLLM)  budget.py  masking.py
│   ├── reports/     builder.py  str_export.py  pdf.py
│   ├── workers/     main.py  consumers.py
│   └── api/         main.py  routers/
├── ui/
│   ├── Home.py
│   └── pages/  1_Alerts.py  2_Case.py  3_Rules.py  4_Models.py  5_Analytics.py  6_Audit.py
├── ml/            train.py  evaluate.py  model_cards/
├── eval/          golden_cases/  llm_evals/  redteam/
├── migrations/    (alembic)
├── tests/         unit/  integration/
└── docs/
```

## 9. Tech Stack

### 9.1 At a Glance

| Layer | Choice |
|---|---|
| Language & tooling | Python 3.12, `uv`, `ruff`, `mypy`, pre-commit |
| API | FastAPI, Pydantic v2, Uvicorn/Gunicorn |
| Persistence | PostgreSQL 16 + pgvector, SQLAlchemy 2, Alembic |
| Cache & queue | Redis 7 (cache + Streams), `arq` workers, APScheduler |
| ML | LightGBM, scikit-learn, SHAP, MLflow, Evidently |
| Graph | Neo4j 5 Community + GDS, NetworkX |
| Agents | LangGraph + Postgres checkpointer |
| LLM | LiteLLM SDK, Presidio (PII masking) |
| RAG | pgvector + Postgres full-text search, `bge-m3` embeddings, cross-encoder reranker |
| UI | Streamlit, streamlit-agraph, Plotly, streamlit-aggrid |
| Auth | Streamlit `st.login` (OIDC) + JWT on API + roles in Postgres |
| Observability | Langfuse, Prometheus, Grafana, structlog (JSON), OpenTelemetry |
| Testing | pytest, Testcontainers, Hypothesis, Promptfoo, Locust |
| Delivery | Docker, Docker Compose, GitHub Actions, Caddy (TLS) |

### 9.2 Core Platform

| Component | Purpose | Key choices & settings |
|---|---|---|
| **Python 3.12** | Single language for API, workers, ML, agents and UI | Type hints everywhere; `asyncio` for I/O-bound code |
| **uv** | Dependency & virtual-env management | One `pyproject.toml` with dependency groups; `uv.lock` committed |
| **FastAPI** | REST API for ingest, scoring, cases, reports | Async endpoints; OpenAPI docs auto-generated; versioned routes (`/api/v1`) |
| **Pydantic v2** | Validation for requests, events, `CaseState`, LLM output | `model_config = ConfigDict(extra="forbid")` to reject unknown fields |
| **pydantic-settings** | Typed configuration from env + YAML | One `Settings` object; secrets only from env |
| **Uvicorn + Gunicorn** | ASGI server | `gunicorn -k uvicorn.workers.UvicornWorker -w <2×CPU>` |

### 9.3 Data & Storage

| Component | Purpose | Key choices & settings |
|---|---|---|
| **PostgreSQL 16** | System of record: transactions, scores, features, cases, evidence, reports, audit | Partition `transactions` and `scores` by month; row-level security on `tenant_id`; WAL archiving for point-in-time recovery |
| **pgvector** | Embeddings for the knowledge base | HNSW index, cosine distance, `vector(1024)` for `bge-m3` |
| **Postgres FTS** | Keyword half of hybrid search | `tsvector` column + GIN index; merged with vector results via reciprocal rank fusion |
| **pgcrypto** | Encrypt the PII token vault | Key supplied from secret manager, never stored in DB |
| **SQLAlchemy 2** | ORM / query layer | Async engine (`asyncpg`); repository pattern per module |
| **Alembic** | Schema migrations | One migration per change; run on deploy before app start |
| **Redis 7** | Feature cache, graph-score cache, rate limiting | AOF persistence on; keys namespaced `tenant:{id}:…`; TTLs per feature window |
| **Redis Streams** | Event bus & job queue (`tx.scored`, `case.investigate`, `graph.upsert`) | Consumer groups per worker type; ack after DB commit; dead-letter stream after 3 failures |

### 9.4 Background Processing

| Component | Purpose | Key choices & settings |
|---|---|---|
| **arq** | Async job workers on Redis | Separate queues: `graph`, `investigate`, `reports`; per-job timeout |
| **APScheduler** | Scheduled jobs | Nightly graph analytics, drift report, retention clean-up, backup checks |
| **Idempotency** | Safe retries | Job key = `entity_id + step`; upserts instead of inserts |

### 9.5 Machine Learning

| Component | Purpose | Key choices & settings |
|---|---|---|
| **LightGBM** | Main supervised risk model | `is_unbalance=True` or class weights; early stopping on PR-AUC |
| **scikit-learn** | Isolation Forest (novelty), preprocessing, metrics | Pipelines saved with the model |
| **SHAP (TreeExplainer)** | Per-transaction explanations | Top-5 features mapped to reason codes (`RC_PASS_THROUGH_24H`) |
| **pandas / Polars** | Feature engineering & training data | Polars for large AMLworld/SAML-D files |
| **MLflow** | Experiment tracking & model registry | Postgres backend + local/S3 artifact store; stages: `staging` → `production` |
| **Evidently** | Drift and data-quality reports | Weekly PSI on features and score distribution |
| **joblib / ONNX** | Model serialisation | Loaded once per API worker at start-up; hot-reload on registry change |

### 9.6 Graph

| Component | Purpose | Key choices & settings |
|---|---|---|
| **Neo4j 5 Community** | Account–entity graph store | Constraints on `Account.id`, `Device.id`; index on `SENT.ts` |
| **Neo4j GDS** | Graph algorithms | Louvain (communities), PageRank, weakly connected components — nightly |
| **neo4j Python driver** | Access from workers | Batched `UNWIND` upserts (1–5k edges per batch) |
| **NetworkX** | Case-time path logic on small subgraphs | Time-respecting paths, cycles ≤ 5 hops on ≤ 200-node subgraph |

### 9.7 Agents & LLM

| Component | Purpose | Key choices & settings |
|---|---|---|
| **LangGraph** | Investigation workflow as a state graph | Typed `CaseState`; conditional edge after Critic; `recursion_limit=25` |
| **langgraph-checkpoint-postgres** | Durable state, resume after crash | Thread ID = `case_id`; enables `interrupt()` for human review |
| **LiteLLM SDK** | One client for any LLM provider | Model per node set in `settings.yaml`; retries, timeouts, fallbacks; cost tracking |
| **Instructor / structured output** | Force JSON matching Pydantic schemas | One repair retry, then fail to "Needs review" |
| **Presidio** | Detect and mask PII before LLM calls | Custom recognisers for Indian identifiers (PAN, IFSC, UPI ID, mobile) |
| **Prompt files** | Versioned prompts | `configs/prompts/<node>_v<n>.md`; version logged with every call |

**Model per agent node**

| Node | Model tier | Temperature | Why |
|---|---|---|---|
| Planner | Small / fast | 0 | Chooses which tools to call — short structured output |
| Narrative | Strong | 0.2 | Writes the case summary and STR draft |
| Critic | Mid-tier | 0 | Checks claims against evidence |
| Embeddings | `bge-m3` (self-hosted) | — | Multilingual, runs locally, no data leaves the system |
| Reranker | `bge-reranker-v2-m3` | — | Improves top-5 precision for retrieval |

### 9.8 User Interface

| Component | Purpose | Key choices & settings |
|---|---|---|
| **Streamlit** | Investigator web app | Multipage (`ui/pages/`), wide layout, custom theme in `.streamlit/config.toml` |
| **httpx** | UI → API client | Passes user's JWT; timeouts; no direct DB access |
| **streamlit-agraph** | Interactive network graph | ≤ 200 nodes per view; colour by risk, size by volume |
| **Plotly** | Charts | Timelines, SHAP bars, KPI trends, drift |
| **streamlit-aggrid** | Alert queue table | Sorting, filtering, multi-select for bulk assign |
| **WeasyPrint** | PDF export of reports | HTML template → PDF with Source Serif 4 |

### 9.9 Security & Identity

| Component | Purpose | Key choices & settings |
|---|---|---|
| **`st.login` (OIDC)** | User sign-in | Google Workspace, Azure AD or Keycloak as identity provider; MFA at the IdP |
| **JWT (PyJWT)** | API authentication | Short-lived tokens; roles + tenant in claims; verified on every request |
| **Roles table** | Authorisation | Analyst, Investigator, MLRO, Admin, Auditor; checked in API dependencies |
| **Caddy** | Reverse proxy | Automatic TLS, security headers, only ports 443 exposed |
| **Secret manager** | Keys & credentials | Cloud secret manager or Docker secrets; rotated ≤ 90 days |
| **Hash-chained audit** | Tamper evidence | Each row stores `sha256(prev_hash + payload)` |

### 9.10 Observability

| Component | Purpose | Key choices & settings |
|---|---|---|
| **Langfuse (self-hosted)** | LLM traces, cost, prompt versions, eval scores | Trace ID = `case_id`; one span per agent node |
| **Prometheus** | Metrics | `prometheus-fastapi-instrumentator`; custom: score latency, queue lag, cost/case |
| **Grafana** | Dashboards & alerts | SLO panels: score p99, case p95, error rate, stream lag |
| **structlog** | Structured JSON logs | `request_id`, `tenant_id`, `case_id` on every line; PII never logged |
| **OpenTelemetry** | Distributed traces API → worker | Propagate trace context through Redis job metadata |

### 9.11 Testing & Quality

| Tool | Used for |
|---|---|
| **pytest** | Unit and integration tests |
| **Testcontainers** | Real Postgres, Redis, Neo4j in integration tests |
| **Hypothesis** | Property tests for rules and graph pattern functions |
| **Promptfoo** | LLM evals: citation correctness, rubric score, red-team prompts |
| **Golden cases** | Fixed cases (e.g. FRD-001 chain) with expected findings |
| **Locust** | Load testing `/score` (target p99 < 200 ms) |
| **ruff / mypy / bandit** | Lint, types, security static checks |

### 9.12 Delivery & Runtime

| Component | Purpose | Key choices & settings |
|---|---|---|
| **Docker** | Container images | Multi-stage builds, slim base, non-root user |
| **Docker Compose** | Run the full system on one VM | Health checks, restart policies, named volumes, internal network |
| **GitHub Actions** | CI/CD | Lint → test → eval gates → build → push image → deploy |
| **Backups** | Data protection | Nightly `pg_dump` + WAL archive to object storage; Neo4j dump nightly; monthly restore test |
| **Hosting** | Runtime | India-region VM (e.g. 8 vCPU / 32 GB for pilot) |

```yaml
# docker-compose.yml (outline)
services:
  api:       { build: ., command: gunicorn fraudshield.api.main:app ..., depends_on: [postgres, redis] }
  worker:    { build: ., command: arq fraudshield.workers.main.Settings }
  scheduler: { build: ., command: python -m fraudshield.workers.scheduler }
  ui:        { build: ., command: streamlit run ui/Home.py }
  postgres:  { image: pgvector/pgvector:pg16 }
  redis:     { image: redis:7, command: redis-server --appendonly yes }
  neo4j:     { image: neo4j:5-community }
  langfuse:  { image: langfuse/langfuse }
  caddy:     { image: caddy:2, ports: ["443:443"] }
```

### 9.13 Dependency Groups (`pyproject.toml`)

```toml
[project]
dependencies = [
  "fastapi", "uvicorn[standard]", "gunicorn", "pydantic>=2", "pydantic-settings",
  "sqlalchemy>=2", "asyncpg", "alembic", "pgvector", "redis", "arq", "apscheduler",
  "neo4j", "networkx", "structlog", "prometheus-fastapi-instrumentator", "pyjwt",
]

[dependency-groups]
ml     = ["lightgbm", "scikit-learn", "shap", "polars", "pandas", "mlflow", "evidently"]
agents = ["langgraph", "langgraph-checkpoint-postgres", "litellm", "instructor",
          "presidio-analyzer", "presidio-anonymizer", "sentence-transformers", "langfuse"]
ui     = ["streamlit", "streamlit-agraph", "streamlit-aggrid", "plotly", "httpx", "weasyprint"]
dev    = ["pytest", "pytest-asyncio", "testcontainers", "hypothesis", "locust",
          "ruff", "mypy", "bandit", "pre-commit"]
```

## 10. Scaling Path (only when needed)

| Trigger | Upgrade |
|---|---|
| > 2k TPS sustained | Redis Streams → Kafka/Redpanda |
| > 100M edges | Neo4j Enterprise / TigerGraph |
| > 10M KB chunks | pgvector → Qdrant |
| Multiple bank customers needing custom UX | Streamlit → React front end |
| Strict residency for LLM | Add vLLM container |
