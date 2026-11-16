from fraudshield.fraud_ml.data import generate,split_by_scenario
from fraudshield.fraud_ml.detector import Detector
from fraudshield.graph_intelligence.graph import investigate
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.schemas import Case
from fraudshield.risk_evaluation.critic import critique

def test_dataset():
    df=generate(500);assert df.tx_id.is_unique;assert {'rapid_pass_through','circular_flow','unusual_spike'}<=set(df.label)

def test_scenario_split():
    a,b=split_by_scenario(generate(500));assert set(a.scenario_id).isdisjoint(set(b.scenario_id))

def test_modules():
    df=generate(500);a,b=split_by_scenario(df);det=Detector().fit(a)
    signals=det.detect(b);assert isinstance(signals,list)
    graph=investigate(b,[s.tx_id for s in signals[:5]])
    assert 'paths' in graph
    ev=Retriever().search('circular flow');assert ev and ev[0].source_id
    c=Case(case_id='TEST',flagged_ids=[s.tx_id for s in signals[:5]],graph=graph,evidence=ev)
    assert critique(c)['human_review_required']
