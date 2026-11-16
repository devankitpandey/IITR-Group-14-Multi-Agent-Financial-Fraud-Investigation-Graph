"""Integrated Milestone 3: use actual ML + graph outputs to retrieve guidance."""
import json
from pathlib import Path
import pandas as pd
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.rag_evidence.evaluation import evaluate


def main():
    root = Path('outputs')
    scored_path = root / 'graph_intelligence' / 'test_scored_with_ml.csv'
    graph_path = root / 'graph_intelligence' / 'graph_investigation.json'
    if not scored_path.exists() or not graph_path.exists():
        raise FileNotFoundError('First run: python -m fraudshield.fraud_ml.run and python -m fraudshield.graph_intelligence.run')
    scored = pd.read_csv(scored_path)
    graph = json.loads(graph_path.read_text(encoding='utf-8'))
    retriever = Retriever()
    flagged = scored.loc[scored['flagged'].astype(bool)] if 'flagged' in scored else scored.head(0)
    results = retriever.search_case(graph=graph, k=5)
    out = root / 'rag_evidence'
    out.mkdir(parents=True, exist_ok=True)
    payload = {'module':'Kishore RAG & Evidence', 'flagged_count':len(flagged),
               'guidance_not_transaction_proof':True,
               'retrieved_guidance':[e.model_dump() for e in results],
               'evaluation':evaluate(retriever)}
    (out/'retrieval_results.json').write_text(json.dumps(payload, indent=2),encoding='utf-8')
    print('Flagged transactions:', len(flagged))
    print('Guidance references:', [e.source_id for e in results])
    print('Hit@3:', payload['evaluation']['hit_rate_at_k'])
    print('Saved:',out/'retrieval_results.json')

if __name__ == '__main__': main()
