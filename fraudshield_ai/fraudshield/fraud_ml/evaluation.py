"""Held-out transaction-level evaluation (separate from graph and report quality)."""
import json
from pathlib import Path
from sklearn.metrics import precision_score,recall_score,f1_score,confusion_matrix
from .data_generator import SUSPICIOUS

def evaluate(scored):
    truth=scored.label.isin(SUSPICIOUS)
    pred=scored.flagged.astype(bool)
    tn,fp,fn,tp=confusion_matrix(truth,pred,labels=[False,True]).ravel()
    return {'rows':len(scored),'tp':int(tp),'fp':int(fp),'tn':int(tn),'fn':int(fn),
            'precision':float(precision_score(truth,pred,zero_division=0)),
            'recall':float(recall_score(truth,pred,zero_division=0)),
            'f1':float(f1_score(truth,pred,zero_division=0)),
            'false_positive_rate':float(fp/(fp+tn)) if fp+tn else 0.0}

def save_metrics(metrics,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(metrics,indent=2),encoding='utf-8')
