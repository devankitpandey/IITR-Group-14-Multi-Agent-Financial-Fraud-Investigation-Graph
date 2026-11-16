"""Run with: python -m fraudshield.fraud_ml.run --output-dir outputs/fraud_ml"""
import argparse
from pathlib import Path
import pandas as pd
from .data_generator import write_datasets
from .model_training import FraudModel
from .evaluation import evaluate,save_metrics

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',default='outputs/fraud_ml')
    parser.add_argument('--background',type=int,default=10000)
    parser.add_argument('--seed',type=int,default=42)
    args=parser.parse_args()
    out=Path(args.output_dir)
    full=write_datasets(out/'data',n_background=args.background,seed=args.seed)
    train=pd.read_csv(out/'data/train.csv')
    validation=pd.read_csv(out/'data/validation.csv')
    test=pd.read_csv(out/'data/test.csv')
    detector=FraudModel(seed=args.seed).fit(train)
    detector.save(out/'models/fraud_detector.joblib')
    # Reload artifact to verify independent inference path.
    loaded=FraudModel.load(out/'models/fraud_detector.joblib')
    val=loaded.score(validation)
    tst=loaded.score(test)
    val.to_csv(out/'data/validation_scored.csv',index=False)
    tst.to_csv(out/'data/test_scored.csv',index=False)
    metrics={'validation':evaluate(val),'test':evaluate(tst)}
    save_metrics(metrics,out/'metrics.json')
    print('Total transactions:',len(full))
    print('Train/validation/test:',len(train),len(validation),len(test))
    print('Held-out metrics:',metrics['test'])
    print('Saved model and scored data under:',out.resolve())

if __name__=='__main__': main()
