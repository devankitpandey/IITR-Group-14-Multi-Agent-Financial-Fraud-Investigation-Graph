"""Owner: Sathish — seven LangGraph agent stages and bounded critic loop."""
from typing import TypedDict,Any
from langgraph.graph import StateGraph,START,END
from fraudshield.schemas import Case
from fraudshield.graph_intelligence.graph import investigate
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.risk_evaluation.critic import risk,critique
class State(TypedDict):
    case: Case
    df: Any
    detector: Any

def detection(s):
    c=s['case'].model_copy(deep=True)
    c.signals=s['detector'].detect(s['df'])
    c.flagged_ids=[x.tx_id for x in sorted(c.signals,key=lambda a:-a.score)[:30]]
    return {'case':c}
def supervisor(s): return {'case':s['case']}
def graph_agent(s):
    c=s['case'].model_copy(deep=True)
    c.graph=investigate(s['df'],c.flagged_ids)
    return {'case':c}
def evidence_agent(s):
    c=s['case'].model_copy(deep=True)
    c.evidence=Retriever().search_case(signals=c.signals, graph=c.graph, k=4)
    return {'case':c}
def risk_agent(s):
    c=s['case'].model_copy(deep=True);c.risk=risk(c.signals,c.graph)
    return {'case':c}
def critic_agent(s):
    c=s['case'].model_copy(deep=True);c.critique=critique(c)
    return {'case':c}
def route(s):
    c=s['case']
    if c.critique.get('approved') or c.retries>=1:return 'report'
    return 'retry'
def retry(s):
    c=s['case'].model_copy(deep=True);c.retries+=1
    return {'case':c}
def report_agent(s):
    c=s['case'].model_copy(deep=True)
    c.report={'case_id':c.case_id,'priority':c.risk.get('priority','Unknown'),'transaction_ids':c.flagged_ids,'indicators':c.risk.get('indicators',[]),'graph_paths':c.graph.get('paths',[]),'source_references':[{'source_id':e.source_id,'section':e.section} for e in c.evidence],'uncertainties':c.critique.get('uncertainties',[]),'critic_issues':c.critique.get('issues',[]),'recommendation':'Refer for human investigation; no automatic blocking or fraud determination.'}
    return {'case':c}
def make_graph():
    g=StateGraph(State)
    for name,fn in [('detection',detection),('supervisor',supervisor),('graph',graph_agent),('evidence',evidence_agent),('risk',risk_agent),('critic',critic_agent),('retry',retry),('report',report_agent)]:g.add_node(name,fn)
    g.add_edge(START,'detection');g.add_edge('detection','supervisor');g.add_edge('supervisor','graph');g.add_edge('graph','evidence');g.add_edge('evidence','risk');g.add_edge('risk','critic')
    g.add_conditional_edges('critic',route,{'report':'report','retry':'retry'})
    g.add_edge('retry','graph');g.add_edge('report',END)
    return g.compile()
