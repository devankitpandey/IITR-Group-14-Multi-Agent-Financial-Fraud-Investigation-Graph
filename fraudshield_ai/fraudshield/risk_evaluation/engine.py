"""Sivaranjani: deterministic, auditable risk and evidence checks.

No customer guilt classification. All decisions require human review.
This module only reads previous modules' outputs; it does not mutate them.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Any
import math
import pandas as pd
from fraudshield.rag_evidence.retriever import DOCS

REQUIRED = {'tx_id','sender','receiver','amount','timestamp'}


def _transactions(df: pd.DataFrame) -> dict[str,dict]:
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError(f'Missing transaction columns: {sorted(missing)}')
    if df.tx_id.isna().any() or df.tx_id.duplicated().any():
        raise ValueError('Transaction IDs must be nonempty and unique')
    rows={}
    for rec in df.to_dict('records'):
        tid=str(rec['tx_id'])
        if not tid.strip(): raise ValueError('Empty transaction ID')
        ts=pd.Timestamp(rec['timestamp'])
        amount=float(rec['amount'])
        if pd.isna(ts) or not math.isfinite(amount) or amount<=0:
            raise ValueError(f'Invalid transaction: {tid}')
        rows[tid]={'tx_id':tid,'sender':str(rec['sender']), 'receiver':str(rec['receiver']),
                   'amount':amount,'timestamp':ts}
    return rows


def _extract_ids(signals):
    result=[]
    for s in signals:
        tid=s.tx_id if hasattr(s,'tx_id') else s.get('tx_id')
        score=s.score if hasattr(s,'score') else s.get('score')
        if not tid or not isinstance(score,(float,int)) or not math.isfinite(score) or not 0<=score<=1:
            raise ValueError('Invalid signal ID or score')
        result.append((str(tid),float(score)))
    return result


def _guidance(evidence):
    docs={d['source_id']:d for d in DOCS}
    issues=[]; citations=[]
    for e in evidence:
        d=e.model_dump() if hasattr(e,'model_dump') else dict(e)
        sid=d.get('source_id','')
        source=docs.get(sid)
        if not source or d.get('excerpt')!=source['text'] or d.get('section')!=source['section']:
            issues.append(f'Unverified guidance citation: {sid}')
        else:
            citations.append({'source_id':sid,'section':source['section'],'kind':'context_only'})
    return citations,issues


def assess_case(df:pd.DataFrame, signals:list, graph:dict, evidence:list, *, case_id='CASE-001') -> dict[str,Any]:
    """Validate transaction-backed claims and issue a conservative triage result.

    Risk is a deterministic *priority heuristic*, never a probability of fraud.
    Graph paths must be supported by actual chronological transaction records.
    Structural cycles are never scored as proven time-ordered circular flow.
    """
    tx=_transactions(df)
    flagged=_extract_ids(signals)
    issues=[]; validated=[]; rejected=[]
    missing_signals=sorted({tid for tid,_ in flagged if tid not in tx})
    if missing_signals: issues.append('Unknown flagged transaction IDs: '+', '.join(missing_signals))
    valid_flagged=[(tid,score) for tid,score in flagged if tid in tx]
    if not valid_flagged: issues.append('No verifiable flagged transactions')
    # A graph can be truncated for display. Validate each candidate against the complete input table.
    for index,path in enumerate(graph.get('temporal_paths',[])):
        ids=path.get('tx_ids',[])
        if len(ids)<2 or len(ids)!=len(set(ids)) or any(tid not in tx for tid in ids):
            rejected.append({'path_index':index,'reason':'missing, duplicate or insufficient transaction IDs'})
            continue
        chain=[tx[tid] for tid in ids]
        continuous=all(a['receiver']==b['sender'] for a,b in zip(chain,chain[1:]))
        ordered=all(a['timestamp']<=b['timestamp'] for a,b in zip(chain,chain[1:]))
        if not continuous or not ordered:
            rejected.append({'path_index':index,'reason':'not a continuous chronological transfer chain'})
            continue
        validated.append({'tx_ids':ids,'accounts':[chain[0]['sender']]+[r['receiver'] for r in chain],
                          'duration_minutes':round((chain[-1]['timestamp']-chain[0]['timestamp']).total_seconds()/60,3),
                          'observed_transfer_volume':round(sum(r['amount'] for r in chain),2),
                          'classification':'candidate_time_respecting_path'})
    if rejected: issues.append(f'{len(rejected)} graph path(s) failed transaction-level validation')
    # Structural cycles may exist but do not prove chronological circular transfers.
    structural_cycle_count=len(graph.get('cycles',[]))
    citations,citation_issues=_guidance(evidence)
    issues.extend(citation_issues)
    if not citations: issues.append('No verified guidance references')
    # No unsupported risk uplift from unverified or structural-only relationships.
    maximum=max((score for _,score in valid_flagged),default=0)
    score=min(100,round(50*maximum + 20*bool(validated) + 5*min(len(valid_flagged),4)))
    indicators=([{'name':'ml_flag','supporting_tx_ids':[tid for tid,_ in valid_flagged],
                  'explanation':'Model flagged transactions for investigation'}] if valid_flagged else [])
    if validated:
        indicators.append({'name':'time_respecting_transfer_chain',
                           'supporting_tx_ids':sorted({tid for p in validated for tid in p['tx_ids']}),
                           'explanation':'Connected, chronological transfers were verified against input records'})
    if structural_cycle_count:
        indicators.append({'name':'structural_cycle_only','supporting_tx_ids':[],
                           'explanation':'Directed graph cycle detected; chronological circular flow not established'})
    priority='High' if score>=70 else 'Medium' if score>=40 else 'Low'
    approved=not issues
    return {
        'case_id':case_id,'risk':{'score':score,'priority':priority,'score_type':'heuristic_triage_not_fraud_probability',
                                'indicators':indicators},
        'evidence_review':{'validated_temporal_paths':validated,'rejected_temporal_paths':rejected,
                           'structural_cycle_count':structural_cycle_count,
                           'verified_guidance':citations,'missing_signal_ids':missing_signals},
        'critic':{'approved':approved,'issues':issues,
                  'uncertainties':['Account ownership, purpose, source of funds and legitimacy are unknown',
                                   'Transaction amounts are not distinct funds',
                                   'Graph traversal may be bounded or truncated'],
                  'human_review_required':True,
                  'review_status':'PENDING_HUMAN_REVIEW'},
        'recommendation':'Human investigator should review source transactions; do not automatically block or label fraud.'
    }
