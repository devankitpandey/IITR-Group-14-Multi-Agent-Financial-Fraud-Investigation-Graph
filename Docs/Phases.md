# FraudShield AI — Delivery Phases

> The build is split into six phases, each ending with a working, demoable result and a clear exit check. Plan for ~4–5 months to a pilot with one squad of 4–6 engineers; the 4-week capstone covers Phases 0–3 in compressed form.

## Phase 0 — Foundation (Week 1–2)
- Repo, `uv`, pre-commit, CI
- Docker Compose: postgres(pgvector), redis, neo4j, langfuse, api, worker, ui
- Schemas v1: `Transaction`, `Score`, `Case`, `Evidence`, `CaseState`
- OIDC login in Streamlit, roles table, audit table
- Load AMLworld HI-Small + SAML-D samples

**Exit:** Login → empty Alerts page; `/health` green; data loaded.

## Phase 1 — Detection (Week 3–5)
- `/ingest`, `/score`; rules YAML; LightGBM + SHAP reason codes
- Features in Postgres + Redis cache
- Baseline metrics (entity/time split): PR-AUC, recall@FPR
- UI: Alerts page (filter, sort, assign)

**Exit:** Score p99 < 200 ms locally; baseline report in `ml/model_cards/`.

## Phase 2 — Graph + Cases (Week 6–8)
- Worker: stream → Neo4j upserts
- Nightly jobs: pass-through, cycles, fan-in/out, Louvain → `mule_score`
- Case service: dedup/grouping, SLA, statuses
- UI: Case page — graph (agraph/PyVis), timeline, reasons

**Exit:** Graph-enhanced model beats baseline on linked-pattern recall.

## Phase 3 — Agentic Investigation (Week 9–12)
- RAG: FATF / FIU-IND / RBI docs → pgvector + FTS
- LangGraph: planner → tools → evidence → risk → narrative → critic → `interrupt()`
- Postgres checkpointer; worker consumes `case.investigate`
- Report JSON + PDF; STR draft; maker-checker
- Eval suite: golden cases, citation correctness, rubric, red-team; CI gate
- Compare: rules-only vs +ML vs +graph vs +agents vs single-prompt LLM

**Exit:** Case file p95 < 120 s; citation ≥ 98%; analysts rate ≥ 4/5.

## Phase 4 — Hardening (Week 13–16)
- Tenancy (row-level security), PII tokenisation, Presidio masking
- Backups + WAL, restore drill; Prometheus/Grafana alerts
- Rules page (edit → backtest → approve), Models page (versions, drift)
- Analytics & Audit pages
- Security review, pen-test basics, runbooks

**Exit:** Restore drill passed; security checklist done.

## Phase 5 — Pilot (Week 17–20)
- One partner in **shadow mode** (score + cases, no action)
- Weekly KPI review; feedback → labels → retrain
- Decide upgrades from Architecture §10 triggers

**Exit:** FP −30%, MTTI −50% for 4 weeks.

---

## Capstone Mapping (4 weeks, 6 members)

| Week | Work | Owners |
|---|---|---|
| 1 | P0 + P1 (Compose, schemas, baseline model, Alerts page) | Lead, ML, UI |
| 2 | P2 (Neo4j patterns, Case page) + RAG index | Graph, RAG, UI |
| 3 | P3 agents + critic + report | Lead, Critic, RAG |
| 4 | Evals, comparison table, red-team, demo | Eval + all |
