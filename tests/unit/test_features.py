
"""Unit tests: feature engineering."""
from fraudshield.features.engineering import FEATURES, engineer


def test_engineer_adds_features(dataset):
    df = engineer(dataset.head(200).copy())
    for col in FEATURES:
        assert col in df.columns, f"missing feature {col}"


def test_engineer_zscores_finite(dataset):
    df = engineer(dataset.head(200).copy())
    # row 0 has no sender history by construction; downstream code fillna(0)
    assert df["amt_z_sender"].iloc[1:].notna().all()
    assert df["hour"].between(0, 23).all()


def test_behavioral_features_use_prior_window_only():
    import pandas as pd

    tx = pd.DataFrame({
        "sender": ["A", "A", "A", "A"],
        "receiver": ["B", "B", "C", "B"],
        "amount": [100, 200, 300, 400],
        "timestamp": pd.to_datetime([
            "2025-01-01 00:00:00", "2025-01-01 00:01:00",
            "2025-01-01 00:02:00", "2025-01-02 01:00:01",
        ]),
    })
    result = engineer(tx)

    assert result["sender_unique_receivers_24h"].tolist() == [0, 1, 1, 2]
    assert result["log_amount"].gt(0).all()
    assert result["hour_sin"].between(-1, 1).all()
    assert result["hour_cos"].between(-1, 1).all()
    assert result["is_weekend"].isin([0, 1]).all()
