"""Fit, persist, reload and score the same sklearn model in separate processes."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from .feature_engineering import build_features,FEATURE_COLUMNS

class FraudModel:
    def __init__(self, seed=42, contamination=.035, high_amount=8000.0, threshold=.65):
        self.model=IsolationForest(n_estimators=150,contamination=contamination,random_state=seed,n_jobs=-1)
        self.high_amount=float(high_amount)
        self.threshold=float(threshold)

    def fit(self, train):
        self.model.fit(build_features(train))
        return self

    def score(self, transactions):
        out=transactions.copy()
        x=build_features(out)
        anomaly=-self.model.decision_function(x)
        out['anomaly_score']=pd.Series(anomaly,index=x.index).reindex(out.index)
        out['high_amount_rule']=(out.amount>=self.high_amount).astype(int)
        out['detection_score']=np.clip(.5+2*out.anomaly_score+.35*out.high_amount_rule,0,1)
        out['flagged']=out.detection_score>=self.threshold
        out['reasons']=[(['high_amount'] if rule else [])+(['model_anomaly'] if a>0 else [])
                        for rule,a in zip(out.high_amount_rule,out.anomaly_score)]
        return out

    def save(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        joblib.dump({'version':1,'feature_columns':FEATURE_COLUMNS,'detector':self},path)

    @staticmethod
    def load(path):
        payload=joblib.load(path)  # Load only artifacts generated locally or from trusted sources.
        if payload['version']!=1 or payload['feature_columns']!=FEATURE_COLUMNS:
            raise ValueError('Incompatible model artifact')
        return payload['detector']
