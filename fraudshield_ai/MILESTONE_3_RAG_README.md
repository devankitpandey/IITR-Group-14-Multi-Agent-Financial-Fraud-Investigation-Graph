# Milestone 3 — Kishore RAG & Evidence (integrated)

This is the full Milestone 2.2 application with a stronger RAG module, not a separate demo.

## Run in PyCharm / Python 3.14

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pip install -r requirements.txt
python -m fraudshield.fraud_ml.run
python -m fraudshield.graph_intelligence.run
python -m fraudshield.rag_evidence.run
python -m pytest -q
```

Inspect `outputs/rag_evidence/retrieval_results.json` for ranked guidance citations and retrieval evaluation.

## Architecture

`Retriever.search(query)` remains compatible with the existing LangGraph workflow. `Retriever.search_case(signals,graph)` builds a case-aware query from observed ML/graph signals. The default uses local TF-IDF and requires no network or API key. Optional `search_chroma` supports local sentence-transformer embeddings and may download a model on first use.

Knowledge sources `FS-GUIDE-001` through `FS-GUIDE-006` are authored **synthetic project guidance**, not regulatory quotations. A retrieved passage is contextual guidance, never transactional proof. The transaction CSV and graph evidence are separate primary data.

Retrieval evaluation uses six known query/source pairs and reports Hit@3 and MRR@3. This is a small smoke benchmark, not a real-world accuracy claim.

### PyCharm breakpoints

- `retriever.py`: `self.vectorizer.fit_transform(...)` to inspect the indexed document corpus
- `retriever.py`: `cosine_similarity(...)` to inspect scores
- `workflow.py`: `evidence_agent` to inspect the real `Case` object and graph context

## Future integration

Sivaranjani's critic should verify that each report's guidance source IDs exist in the knowledge base and that factual claims cite transaction IDs.
