import pandas as pd
from fraudshield.schemas import Signal, Evidence
from fraudshield.risk_evaluation.engine import assess_case
from fraudshield.rag_evidence.retriever import DOCS


def transactions():
    return pd.DataFrame([
        {'tx_id':'T1','sender':'A','receiver':'B','amount':9800,'timestamp':'2026-01-01T08:00:00'},
        {'tx_id':'T2','sender':'B','receiver':'C','amount':9500,'timestamp':'2026-01-01T08:04:00'},
        {'tx_id':'T3','sender':'C','receiver':'D','amount':9300,'timestamp':'2026-01-01T08:08:00'},
    ])

def evidence():
    d=DOCS[0]
    return [Evidence(source_id=d['source_id'],section=d['section'],excerpt=d['text'],relevance=.8)]

def path(ids=('T1','T2','T3')):
    return {'temporal_paths':[{'tx_ids':list(ids)}],'cycles':[]}

def test_verified_chain_and_human_review():
    result=assess_case(transactions(),[Signal(tx_id='T1',score=.9)],path(),evidence())
    assert result['critic']['approved']
    assert result['critic']['human_review_required']
    assert result['risk']['priority']=='High'
    assert result['evidence_review']['validated_temporal_paths'][0]['duration_minutes']==8

def test_missing_transaction_rejected():
    result=assess_case(transactions(),[Signal(tx_id='MISSING',score=.9)],path(),evidence())
    assert not result['critic']['approved']
    assert result['evidence_review']['missing_signal_ids']==['MISSING']

def test_reverse_chain_rejected():
    result=assess_case(transactions(),[Signal(tx_id='T1',score=.8)],path(('T2','T1')),evidence())
    assert not result['critic']['approved']
    assert result['evidence_review']['rejected_temporal_paths']

def test_tampered_guidance_rejected():
    bad=[Evidence(source_id=DOCS[0]['source_id'],section=DOCS[0]['section'],excerpt='fabricated text')]
    result=assess_case(transactions(),[Signal(tx_id='T1',score=.9)],path(),bad)
    assert not result['critic']['approved']
    assert 'Unverified guidance' in ' '.join(result['critic']['issues'])

def test_structural_cycle_not_proof():
    result=assess_case(transactions(),[Signal(tx_id='T1',score=.9)],{'temporal_paths':[],'cycles':[['A','B','C']]},evidence())
    assert not result['evidence_review']['validated_temporal_paths']
    assert result['evidence_review']['structural_cycle_count']==1
    assert any(x['name']=='structural_cycle_only' for x in result['risk']['indicators'])

def test_no_signals_requires_review():
    result=assess_case(transactions(),[],{'temporal_paths':[],'cycles':[]},evidence())
    assert result['risk']['score']==0
    assert not result['critic']['approved']

def test_duplicate_transaction_ids_rejected():
    df=pd.concat([transactions(),transactions().iloc[:1]],ignore_index=True)
    try:
        assess_case(df,[],{},[])
        assert False
    except ValueError as exc:
        assert 'unique' in str(exc)

def test_missing_guidance_requires_review():
    result=assess_case(transactions(),[Signal(tx_id='T1',score=.8)],path(),[])
    assert not result['critic']['approved']
    assert 'No verified guidance references' in result['critic']['issues']
