"""Run Milestone 4 after fraud_ml, graph_intelligence, rag_evidence."""
import argparse
import json
from pathlib import Path
import pandas as pd
from fraudshield.schemas import Signal, Evidence
from .engine import assess_case


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--outputs',default='outputs')
    args=p.parse_args()
    root=Path(args.outputs)
    graph_dir=root/'graph_intelligence'
    scored_file=graph_dir/'test_scored_with_ml.csv'
    graph_file=graph_dir/'graph_investigation.json'
    rag_file=root/'rag_evidence'/'retrieval_results.json'
    for f in (scored_file,graph_file,rag_file):
        if not f.exists(): raise SystemExit(f'Missing {f}; run ML, Graph, and RAG modules first')
    scored=pd.read_csv(scored_file)
    graph=json.loads(graph_file.read_text(encoding='utf-8'))
    rag=json.loads(rag_file.read_text(encoding='utf-8'))
    flagged=scored.loc[scored.flagged.astype(bool)]
    signals=[Signal(tx_id=str(r.tx_id),score=float(r.detection_score),
                    reasons=['model_or_rule_flag']) for r in flagged.itertuples()]
    guidance=[Evidence.model_validate(e) for e in rag.get('retrieved_guidance',[])]
    result=assess_case(scored,signals,graph,guidance,case_id='HELDOUT-GRAPH-001')
    out=root/'risk_evaluation';out.mkdir(parents=True,exist_ok=True)
    path=out/'case_assessment.json'
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Case:',result['case_id'])
    print('Priority:',result['risk']['priority'],'score:',result['risk']['score'])
    print('Validated temporal paths:',len(result['evidence_review']['validated_temporal_paths']))
    print('Rejected paths:',len(result['evidence_review']['rejected_temporal_paths']))
    print('Critic approved:',result['critic']['approved'])
    print('Human review required:',result['critic']['human_review_required'])
    print('Saved:',path.resolve())

if __name__=='__main__': main()
