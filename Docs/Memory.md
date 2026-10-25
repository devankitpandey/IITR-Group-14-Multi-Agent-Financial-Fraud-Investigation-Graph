# FraudShield AI — Project Memory

> Living record of the project's context, principles and decisions. Update it whenever a decision is made or changed, so every team member (and coding agent) works from the same picture.

## 1. Snapshot

| Key | Value |
|---|---|
| Product | Fraud/AML scoring + graph + agentic investigation |
| Architecture | Modular monolith, Python only |
| Containers | api, worker, scheduler, ui + postgres(pgvector), redis, neo4j, langfuse |
| UI | Streamlit (thin client over FastAPI) |
| Stage | Phase 0 |

## 2. Non-Negotiables

1. No LLM in `/score`
2. Every AI claim cites `evidence_id`; numbers from code
3. Human approves reports/STRs (maker-checker)
4. PII tokenised + masked for LLM
5. Rules-only fallback
6. Versioned data, models, rules, prompts

## 3. Decisions

| ID | Decision | Why | Status |
|---|---|---|---|
| D-11 | INR is the base currency (`amount_base`); all amounts converted via a fixed, versioned FX table | Built for Indian banks; rules and thresholds (₹10 lakh etc.) apply directly | Accepted |
| D-10 | Streamlit UI over API, `st.login` OIDC | Simplicity, Python team | Accepted |
| D-09 | Modular monolith with clear module boundaries | One deploy unit, low ops overhead | Accepted |
| D-08 | Redis Streams for events and job queues | Sufficient up to ~2k TPS | Accepted (scaling trigger defined) |
| D-07 | Postgres + pgvector for data, vectors, checkpoints, audit | One DB | Accepted |
| D-06 | Neo4j Community for graph | Cypher + GDS, free | Accepted |
| D-05 | LiteLLM SDK inside the app | Provider-agnostic, no extra service | Accepted |
| D-04 | 3 LLM nodes only (planner, narrative, critic) | Cost, determinism | Accepted |
| D-03 | Entity + time split | Leakage | Accepted |
| D-02 | Recommend-only; no auto-block/auto-file | Liability | Accepted |
| D-01 | Docker Compose deploy | Simple; K3s later | Accepted |

## 4. Scaling Triggers

| When | Then |
|---|---|
| > 2k TPS | Kafka / Redpanda |
| > 100M edges | Neo4j Enterprise / TigerGraph |
| > 10M chunks | Qdrant |
| Complex multi-tenant UX | React front end |
| LLM residency mandate | vLLM container |

## 5. Datasets

- ⭐ **IBM AMLworld** (HI-Small to start) — primary, laundering patterns labeled
- ⭐ **SAML-D** — 28 typologies, look-alikes for FP testing
- **AMLSim** — custom scenarios & load tests
- **PaySim** — transaction-only baseline
- **Elliptic / Elliptic++** — graph ML (stretch)
- **RAG KB:** FATF typologies & red flags, FinCEN advisories, Egmont cases, FIU-IND red flags/STR guidance, RBI KYC Master Direction, Wolfsberg

Sample by account neighbourhood (k-hop around seeds) to keep chains intact.

## 6. Key Numbers

Score p99 < 200 ms · case p95 < 120 s · cycles ≤ 5 hops · critic retries ≤ 2 · ₹5/case LLM · RPO 15 min · retention ≥ 5 yrs

## 7. Open Questions

- [ ] LLM provider with India region vs self-host from day 1?
- [ ] AgGrid licence (community enough?)
- [ ] STR export format for first release: PDF + CSV or FINnet XML?

## 8. Change Log

- Initial architecture and project documents created
- 2026-10-25: D-11 — base currency fixed to INR (was "INR or USD" in Data.md)
- 2026-10-25: Data.md review fixes — raw timestamps read as IST (not UTC), key duplicates kept by default, entity-disjoint rule scoped to suspicious accounts, data folder renamed `datasets/`, full `CanonicalTx` model
