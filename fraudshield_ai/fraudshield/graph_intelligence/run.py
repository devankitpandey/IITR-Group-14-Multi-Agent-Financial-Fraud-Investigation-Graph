"""Run AFTER fraud_ml.run: python -m fraudshield.graph_intelligence.run"""
import argparse
import json
from pathlib import Path
import pandas as pd
from fraudshield.fraud_ml.model_training import FraudModel
from .graph import investigate
from .visualization import make_figure
from .focused import export_focused_cases


def main():
    parser = argparse.ArgumentParser(description='Integrated Fraud ML → Graph investigation')
    parser.add_argument('--ml-dir', default='outputs/fraud_ml')
    parser.add_argument('--output-dir', default='outputs/graph_intelligence')
    parser.add_argument('--max-seeds', type=int, default=30)
    args = parser.parse_args()
    ml_dir = Path(args.ml_dir)
    test_file = ml_dir / 'data' / 'test.csv'
    model_file = ml_dir / 'models' / 'fraud_detector.joblib'
    if not test_file.exists() or not model_file.exists():
        raise SystemExit('First run: python -m fraudshield.fraud_ml.run')
    test = pd.read_csv(test_file)
    detector = FraudModel.load(model_file)
    scored = detector.score(test)
    flagged = scored.loc[scored.flagged].sort_values('detection_score', ascending=False)
    seeds = flagged.tx_id.astype(str).head(args.max_seeds).tolist()
    result = investigate(test, seeds)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'graph_investigation.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    make_figure(result).write_html(str(out / 'account_network.html'), include_plotlyjs=True)
    scored.to_csv(out / 'test_scored_with_ml.csv', index=False)
    cases = export_focused_cases(test, seeds, out / 'focused_cases')
    print('Input test transactions:', len(test))
    print('ML-flagged transactions:', len(flagged))
    print('Graph seed transactions:', len(seeds))
    print('Time-respecting candidate paths:', len(result['temporal_paths']))
    print('Structural cycles:', len(result['cycles']))
    print('Focused investigation pages:', len(cases))
    print('Open focused case selector:', (out / 'focused_cases' / 'investigations.html').resolve())
    print('Saved integrated ML + Graph results to:', out.resolve())

if __name__ == '__main__':
    main()
