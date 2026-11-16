"""Owner: Sivaranjani — compare A/B/C on held-out scenarios; no invented uplift."""
import json
from fraudshield.fraud_ml.data import generate,split_by_scenario
from fraudshield.fraud_ml.detector import Detector
from fraudshield.graph_intelligence.graph import investigate
from fraudshield.risk_evaluation.critic import detection_metrics
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.schemas import Case
from fraudshield.risk_evaluation.critic import critique

df=generate();train,test=split_by_scenario(df)
detector=Detector().fit(train)
scores=detector.score(test)
y=(scores.label!='normal').astype(int)
a=(scores.score>=.65).astype(int)
# Graph-augmented alerting: connected components with >=2 flagged edges.
flagged=scores.loc[a.astype(bool),'tx_id'].tolist()
g=investigate(test,flagged)
linked={e['tx_id'] for e in g['edges'] if e['source'] in {n for p in g['paths'] for n in p} or e['target'] in {n for p in g['paths'] for n in p}}
b=((scores.score>=.65)|scores.tx_id.isin(linked)).astype(int)
case=Case(case_id='EVAL',flagged_ids=flagged,graph=g,evidence=Retriever().search('circular flow rapid pass-through'))
case.critique=critique(case)
print(json.dumps({'A_transaction_only':detection_metrics(y,a),'B_graph_augmented':detection_metrics(y,b),'C_full_agents':{'detection':detection_metrics(y,b),'evidence_source_count':len(case.evidence),'critic_approved':case.critique['approved'],'note':'Investigation quality needs separate human scoring; C shares B alerting.'}},indent=2))
