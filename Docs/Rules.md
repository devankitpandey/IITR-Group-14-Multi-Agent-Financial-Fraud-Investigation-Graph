# FraudShield AI — Engineering Rules

> What to use and what to avoid when building FraudShield AI. These rules keep the system simple, safe, auditable and consistent across the team.

## ✅ Use

- **Modular monolith**: one package, clear modules (`scoring`, `graph`, `cases`, `agents`…); modules talk via service functions, not each other's tables
- **Pydantic everywhere**: API, events, `CaseState`, LLM output
- **Config over code**: thresholds in `settings.yaml`, rules in `rules.yaml`, prompts in `configs/prompts/`
- **Deterministic first**: math, counts, dates, paths in code; LLM only plans, writes, critiques
- **Idempotency**: `tx_id` unique; stream consumers ack after commit
- **Fallbacks**: model/graph down → rules-only; LLM down → manual case file
- **Postgres as the hub**: data, vectors, checkpoints, audit
- **Alembic migrations** for every schema change
- **Langfuse traces** linked to `case_id`
- **Time + entity split** for model training; fixed seeds

## ❌ Avoid

| Avoid | Why |
|---|---|
| New services/infra without a scaling trigger | Complexity creep |
| LLM in `/score` path | Latency, cost, risk |
| Streamlit reading DB directly | Bypasses auth, audit, tenancy |
| Heavy compute inside Streamlit callbacks | Blocks UI; push to API/worker |
| Multi-hop graph queries at score time | Use cached `mule_score` |
| LLM computing numbers | Hallucination |
| Write tools for agents | Safety |
| Raw PII to LLM / logs | Privacy |
| Unbounded loops/retries | Cost, hangs |
| Accusatory language ("fraudster") | Legal/tone |
| Random train/test split | Leakage |

## Streamlit Rules

- UI = thin client over FastAPI (`httpx`), JWT from `st.login` session
- `st.cache_data(ttl=30)` for lists; never cache PII-revealed data
- Use `st.session_state` only for UI state (selected case, filters)
- Long actions → call API → poll status (`st.status`, `st.fragment(run_every=…)`)
- Role checks in API, **and** hide controls in UI
- Every "Reveal PII" / approve / close → API call that writes audit

```python
case = api.get(f"/cases/{case_id}").json()
with st.status("Investigating…") as s:
    while case["status"] == "investigating":
        time.sleep(2); case = api.get(f"/cases/{case_id}").json()
    s.update(label="Ready for review", state="complete")
```

## Agent Rules

- Max 2 critic retries; `recursion_limit=25`; 30 s per LLM call; per-case ₹ budget
- Tools read-only, tenant-scoped, return objects with `evidence_id`
- Retrieved docs/customer text in `<data>` tags; never treated as instructions
- Human `interrupt()` before report finalisation

## Security

- OIDC login; roles in DB; MFA at IdP
- Secrets via env from a secret manager (not committed)
- TLS at reverse proxy (Caddy/Nginx); internal network for DB/Redis/Neo4j
- Maker-checker on STR approve, rule change, model promote
- Daily encrypted backups + WAL archiving; restore tested monthly

## Code Quality

- `ruff`, `mypy` (strict on `core/` `agents/`), `pytest`, pre-commit
- CI gates: unit + integration (Testcontainers) + golden cases + LLM eval (citation ≥ 98%) + red-team
- Files ≤ 300 lines; functions small; no global state outside `config`

## Definition of Done

- [ ] Typed I/O + tests
- [ ] Audit event for user actions
- [ ] Metrics/trace added
- [ ] Config-driven
- [ ] Memory.md updated if a decision changed
