"""Milestone 5: complete per-case LangGraph orchestration with evidence validation.

No existing ML, graph, RAG, risk, or legacy workflow implementation is changed.
The supplied detector is a fitted Detector/FraudModel. Ground truth is NEVER
used to decide which transactions are flagged or to retrieve evidence.
"""
from __future__ import annotations
from typing import Any, TypedDict
import pandas as pd
from langgraph.graph import StateGraph, START, END
from fraudshield.schemas import Signal
from fraudshield.graph_intelligence.graph import investigate
from fraudshield.rag_evidence.retriever import Retriever
from fraudshield.risk_evaluation.engine import assess_case

class InvestigationState(TypedDict, total=False):
    case_id: str
    transactions: Any
    detector: Any
    signals: list
    flagged_ids: list[str]
    graph: dict
    guidance: list
    assessment: dict
    report: dict
    errors: list[str]
    retries: int


def detection(state):
    df = state['transactions']
    # Preserve all signals, including negative outcomes (no model flags).
    signals = state['detector'].detect(df)
    return {'signals':signals, 'flagged_ids':[s.tx_id for s in signals]}


def graph_investigation(state):
    # If nothing is flagged, still build a graph of the supplied case so the
    # dashboard can show what was observed and why no ML alert was issued.
    df = state['transactions']
    ids = state.get('flagged_ids', [])
    return {'graph':investigate(df, ids if ids else df.tx_id.astype(str).tolist(), max_paths=24)}


def retrieve(state):
    return {'guidance':Retriever().search_case(signals=state['signals'], graph=state['graph'], k=4)}


def validate(state):
    return {'assessment':assess_case(state['transactions'], state['signals'],
                                    state['graph'], state['guidance'], case_id=state['case_id'])}


def critic_route(state):
    # Bounded review loop: a second pass cannot silently invent evidence.
    if state['assessment']['critic']['approved'] or state.get('retries', 0) >= 1:
        return 'report'
    return 'review'


def review(state):
    # Deterministic retry; unresolved issues are explicitly retained in report.
    return {'retries':state.get('retries',0)+1}


def reporting(state):
    a = state['assessment']
    df = state['transactions']
    return {'report':{
        'case_id':state['case_id'],
        'transactions':len(df),
        'flagged_transaction_ids':state['flagged_ids'],
        'flagged_count':len(state['flagged_ids']),
        'graph_temporal_paths':len(state['graph'].get('temporal_paths',[])),
        'structural_cycles':len(state['graph'].get('cycles',[])),
        'guidance_source_ids':[e.source_id for e in state['guidance']],
        'risk':a['risk'], 'evidence_review':a['evidence_review'],
        'critic':a['critic'],
        'review_attempts':state.get('retries',0),
        'human_review_required':True,
        'recommendation':a['recommendation'],
        'model_flagged':bool(state['flagged_ids']),
        'warning':'Synthetic demo; no fraud determination or automatic blocking.'
    }}


def make_integrated_graph():
    graph = StateGraph(InvestigationState)
    for name, fn in [('detection',detection),('graph',graph_investigation),
                     ('retrieve',retrieve),('validate',validate),('review',review),
                     ('report',reporting)]:
        graph.add_node(name,fn)
    graph.add_edge(START,'detection')
    graph.add_edge('detection','graph')
    graph.add_edge('graph','retrieve')
    graph.add_edge('retrieve','validate')
    graph.add_conditional_edges('validate',critic_route,{'review':'review','report':'report'})
    graph.add_edge('review','validate')
    graph.add_edge('report',END)
    return graph.compile()


def investigate_case(df:pd.DataFrame, detector, case_id:str) -> dict:
    """Public integration interface for the future Streamlit dashboard."""
    if df.empty:
        raise ValueError('Case must contain at least one transaction')
    result = make_integrated_graph().invoke({
        'case_id':case_id, 'transactions':df, 'detector':detector,
        'retries':0, 'errors':[]
    })
    return result['report']
