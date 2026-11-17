"""Integration adapter: existing LangGraph workflow calls Detector.fit/detect."""
from fraudshield.schemas import Signal
from .model_training import FraudModel
from .feature_engineering import build_features as features

class Detector:
    def __init__(self,seed=42):
        self.engine=FraudModel(seed=seed)

    def fit(self,train):
        self.engine.fit(train)
        return self

    def score(self,df):
        result=self.engine.score(df)
        # Legacy score column consumed by existing dashboard/evaluation.
        return result.assign(score=result['detection_score'],anomaly=result['anomaly_score'],rule=result['high_amount_rule'])

    def detect(self,df,threshold=.65):
        scored=self.score(df)
        return [Signal(tx_id=str(r.tx_id),score=float(r.score),reasons=r.reasons)
                for r in scored.itertuples() if r.score>=threshold]
