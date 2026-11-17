
"""Shared pytest fixtures and path setup.

Run from the project root:  python -m pytest tests/ -q
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def dataset():
    """Small synthetic dataset for unit tests (deterministic seed)."""
    from fraudshield.data.dataset import build_dataset
    return build_dataset(seed=1)


@pytest.fixture(scope="session")
def splits(dataset):
    """(train, holdout) split frames with epoch _ts on holdout."""
    import pandas as pd
    train = dataset[dataset["split"] == "dev"]
    hold = dataset[dataset["split"] == "holdout"]
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    return train, hold
