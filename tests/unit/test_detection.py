
"""Unit tests: fraud detection agent."""
from fraudshield.agents.detection import FraudDetectionAgent


def test_fit_score_run(dataset):
    train = dataset[dataset["split"] == "dev"]
    hold = dataset[dataset["split"] == "holdout"]
    agent = FraudDetectionAgent().fit(train)
    scored = agent.score(hold.head(100))
    assert "score" in scored.columns
    assert scored["score"].between(0, 1).all()
    flags = agent.run(hold.head(100))
    assert all(f.score >= agent.threshold for f in flags)
    assert all(isinstance(f.reasons, list) and f.reasons for f in flags)


def test_flags_are_txflag(dataset):
    from fraudshield.core.state import TxFlag
    train = dataset[dataset["split"] == "dev"]
    agent = FraudDetectionAgent().fit(train)
    flags = agent.run(dataset[dataset["split"] == "holdout"].head(50))
    assert all(isinstance(f, TxFlag) for f in flags)
