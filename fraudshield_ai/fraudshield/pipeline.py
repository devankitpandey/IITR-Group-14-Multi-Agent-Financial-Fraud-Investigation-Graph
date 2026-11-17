"""Owner: Sathish — integration entry point."""
from fraudshield.schemas import Case
from fraudshield.fraud_ml.data import generate,split_by_scenario
from fraudshield.fraud_ml.detector import Detector
from fraudshield.orchestration.workflow import make_graph

def run(n=10000,seed=42):
    df=generate(n=n,seed=seed)
    train,test=split_by_scenario(df,seed)
    model=Detector(seed).fit(train)
    result=make_graph().invoke({'case':Case(case_id='FRD-DEMO-001'),'df':test,'detector':model})
    return result['case'],train,test,model
