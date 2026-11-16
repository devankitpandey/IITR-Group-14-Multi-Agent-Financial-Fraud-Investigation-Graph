"""Execute all 14 synthetic case investigations through the LangGraph workflow.

Run: python -m fraudshield.orchestration.run
Prerequisite: python -m fraudshield.fraud_ml.run
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd
from fraudshield.fraud_ml.model_training import FraudModel
from fraudshield.fraud_ml.scenario_catalog import CATALOG, export_catalog
from fraudshield.orchestration.integrated import investigate_case
from fraudshield.orchestration.pattern_detection import BehavioralDetector


class SavedModelAdapter:
    """Adapter: use the exact saved ML model, not a newly trained demo model."""
    def __init__(self, model):
        self.model=model

    def detect(self, df):
        from fraudshield.schemas import Signal
        scored=self.model.score(df)
        return [Signal(tx_id=str(r.tx_id),score=float(r.detection_score),reasons=r.reasons)
                for r in scored.itertuples() if bool(r.flagged)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',default='outputs/fraud_ml/models/fraud_detector.joblib')
    p.add_argument('--output-dir',default='outputs/milestone5')
    args=p.parse_args()
    if not Path(args.model).exists():
        raise SystemExit('Model missing. First run: python -m fraudshield.fraud_ml.run')
    detector=BehavioralDetector(FraudModel.load(args.model))
    out=Path(args.output_dir)
    catalog=out/'test_cases'
    export_catalog(catalog)
    reports=out/'reports'; reports.mkdir(parents=True,exist_ok=True)
    summary=[]
    for case_id,pattern,expected,description in CATALOG:
        df=pd.read_csv(catalog/f'{case_id}.csv')
        report=investigate_case(df,detector,case_id)
        report['detection_diagnostics']=detector.last_diagnostics
        (reports/f'{case_id}.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
        summary.append({'case_id':case_id,'pattern':pattern,'expected_suspicious':expected,
                        'model_flagged':report['model_flagged'],
                        'raw_ml_flagged':bool(detector.last_diagnostics['raw_ml_flagged_ids']),
                        'behavioral_patterns':';'.join(sorted({p['pattern'] for p in detector.last_diagnostics['behavioral_patterns']})),
                        'flagged_count':report['flagged_count'],
                        'priority':report['risk']['priority'],
                        'risk_score':report['risk']['score'],
                        'temporal_paths':report['graph_temporal_paths'],
                        'structural_cycles':report['structural_cycles'],
                        'critic_approved':report['critic']['approved'],
                        'human_review_required':report['human_review_required']})
        print(f'{case_id:20} expected={str(expected):5} flagged={str(report["model_flagged"]):5} '
              f'priority={report["risk"]["priority"]:6} paths={report["graph_temporal_paths"]}')
    pd.DataFrame(summary).to_csv(out/'case_summary.csv',index=False)
    print('Saved case data, case_summary.csv and individual reports under:',out.resolve())
    print('Note: expected_suspicious is synthetic ground truth, NOT a fraud finding.')

if __name__=='__main__':main()
