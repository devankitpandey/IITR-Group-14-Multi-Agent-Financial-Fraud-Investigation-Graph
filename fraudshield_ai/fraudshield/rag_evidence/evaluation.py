"""Retrieval quality tests with independently specified synthetic questions."""
from fraudshield.rag_evidence.retriever import Retriever
QUERIES = [
 ('How to investigate rapid pass through transfers in a chain?', 'FS-GUIDE-001'),
 ('What does a circular flow transfer cycle mean?', 'FS-GUIDE-002'),
 ('How to investigate an unusual transaction spike?', 'FS-GUIDE-003'),
 ('Could payroll treasury settlement be legitimate lookalikes?', 'FS-GUIDE-004'),
 ('How should evidence provenance and source IDs be recorded?', 'FS-GUIDE-005'),
 ('Should an alert be blocked automatically or reviewed by a human?', 'FS-GUIDE-006'),
]
def evaluate(retriever=None, k=3):
    retriever = retriever or Retriever()
    rows = []
    for question, expected in QUERIES:
        actual = [e.source_id for e in retriever.search(question, k=k)]
        rows.append({'query':question, 'expected':expected, 'retrieved':actual,
                     'hit_at_k': expected in actual, 'reciprocal_rank':1/(actual.index(expected)+1) if expected in actual else 0})
    return {'queries':len(rows), 'hit_rate_at_k':sum(x['hit_at_k'] for x in rows)/len(rows),
            'mrr_at_k':sum(x['reciprocal_rank'] for x in rows)/len(rows), 'details':rows}
