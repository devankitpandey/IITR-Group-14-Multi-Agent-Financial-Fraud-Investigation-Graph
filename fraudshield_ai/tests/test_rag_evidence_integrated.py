import json
from pathlib import Path
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.rag_evidence.evaluation import evaluate
from fraudshield.schemas import Signal

def test_retriever_source_citations():
    results=Retriever().search('circular flow directed transfer cycle', k=3)
    assert results and results[0].source_id == 'FS-GUIDE-002'
    assert all(x.excerpt and x.section and 0 <= x.relevance <= 1 for x in results)

def test_empty_query_no_hallucination():
    assert Retriever().search('') == []
    assert Retriever().search('zzzzzzz_unknown_token_987') == []

def test_retrieval_eval():
    metrics=evaluate()
    assert metrics['queries']==6
    assert metrics['hit_rate_at_k'] >= .8

def test_case_aware_retrieval():
    result=Retriever().search_case(signals=[Signal(tx_id='X',score=.9,reasons=['high amount'])],graph={'paths':[{'tx_ids':['X']}], 'cycles':[]},k=5)
    assert result and any(x.source_id=='FS-GUIDE-001' for x in result)

def test_knowledge_validation(tmp_path):
    path=tmp_path/'bad.json'
    path.write_text(json.dumps([{'source_id':'X','section':'A','text':'B'}]))
    try:
        Retriever(path)
        assert False, 'expected invalid document error'
    except ValueError:
        pass

def test_ground_truth_ignored():
    r=Retriever()
    a=r.search_case(graph={'paths':[]},labels=['circular_flow'])
    b=r.search_case(graph={'paths':[]},labels=['normal'])
    assert [x.source_id for x in a]==[x.source_id for x in b]
