"""Transaction data sources: one internal table for every dataset the app can run on.

Every source returns the same **internal transaction frame**:

* canonical columns (``Docs/Data.md`` §3): ``tx_id, ts, src_acct, dst_acct, amount_base,
  is_suspicious, typology, scenario_id, source_dataset`` plus ``eval_exclude`` / ``exclude_reason``;
* the app's working aliases, so agents, UI and evaluation code run unchanged:

  ====================  ==============================================================
  alias                 meaning
  ====================  ==============================================================
  ``sender``            ``src_acct``
  ``receiver``          ``dst_acct``
  ``amount``            ``amount_base`` (INR for processed data, Memory.md D-11)
  ``timestamp``         ``ts`` as naive UTC
  ``scenario``          ``"normal"`` for non-suspicious rows, else the typology name
                        (``"laundering"`` when the dataset gives no type)
  ``split``             ``"dev"`` (train), ``"val"``, ``"holdout"`` (test)
  ====================  ==============================================================

Innocent look-alike scenarios (payroll, refunds…) keep their name in ``typology`` but
have ``scenario == "normal"``, because ``scenario != "normal"`` is the app's label.

Select the source with ``FRAUDSHIELD_DATA_SOURCE=synthetic|processed`` (see ``Settings``).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from ..core.config import Settings, get_settings
from ..core.exceptions import ConfigurationError, DatasetError
from .dataset import ensure_data

ALIAS_COLUMNS = ["tx_id", "sender", "receiver", "amount", "timestamp", "scenario", "split"]
CANONICAL_COLUMNS = ["ts", "src_acct", "dst_acct", "amount_base", "is_suspicious", "typology",
                     "scenario_id", "source_dataset", "eval_exclude", "exclude_reason"]
REQUIRED_COLUMNS = ALIAS_COLUMNS + CANONICAL_COLUMNS
SPLIT_MAP = {"train": "dev", "val": "val", "test": "holdout"}
PROCESSED_SPLITS = tuple(SPLIT_MAP)


@runtime_checkable
class TransactionSource(Protocol):
    """Anything that can produce the internal transaction frame."""

    name: str

    def available(self) -> bool:
        """True when the underlying files exist (no loading, no generation)."""

    def load(self) -> pd.DataFrame:
        """Return the validated internal transaction frame, sorted by time."""

    def describe(self) -> dict:
        """Short facts for UI / health output (label, currency, synthetic or not)."""


def validate_frame(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Check the internal-frame contract; raise DatasetError with a clear message."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DatasetError(f"{source}: missing columns {missing}", detail={"missing": missing})
    if df["tx_id"].duplicated().any():
        dups = df.loc[df["tx_id"].duplicated(), "tx_id"].head(3).tolist()
        raise DatasetError(f"{source}: duplicate tx_id values, e.g. {dups}")
    for col in ("sender", "receiver", "amount", "timestamp", "split"):
        if df[col].isna().any():
            raise DatasetError(f"{source}: column '{col}' has missing values")
    if not {"dev", "holdout"} <= set(df["split"].unique()):
        raise DatasetError(f"{source}: needs both 'dev' and 'holdout' rows, got {sorted(df['split'].unique())}")
    label = df["scenario"] != "normal"
    if not (label == df["is_suspicious"].astype(bool)).all():
        raise DatasetError(f"{source}: 'scenario' and 'is_suspicious' disagree")
    return df


class SyntheticCsvSource:
    """The original synthetic CSV (``data/transactions.csv``), generated on first use."""

    name = "synthetic"

    def __init__(self, data_dir: str = "data", seed: int = 42):
        self.data_dir = data_dir
        self.seed = seed

    def available(self) -> bool:
        return os.path.isfile(os.path.join(self.data_dir, "transactions.csv"))

    def load(self) -> pd.DataFrame:
        path = ensure_data(self.data_dir, seed=self.seed)
        df = pd.read_csv(path)
        df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed")
        suspicious = df["scenario"] != "normal"
        df = df.assign(
            ts=df["timestamp"].dt.tz_localize("UTC"),
            src_acct=df["sender"], dst_acct=df["receiver"], amount_base=df["amount"],
            is_suspicious=suspicious,
            typology=df["scenario"].where(suspicious, None),
            scenario_id=None, source_dataset="synthetic",
            eval_exclude=False, exclude_reason=None,
        )
        return validate_frame(df.sort_values("timestamp", kind="stable").reset_index(drop=True), self.name)

    def describe(self) -> dict:
        return {"source": self.name, "label": "Synthetic demo data", "currency": "INR",
                "synthetic": True, "location": os.path.join(self.data_dir, "transactions.csv")}


class ProcessedParquetSource:
    """Train / val / test Parquet files written by ``notebooks/02_sample_split_features.ipynb``."""

    name = "processed"

    def __init__(self, processed_dir: str = "datasets/processed", dataset: str = "amlworld"):
        self.dataset = dataset
        self.root = Path(processed_dir) / dataset

    def _files(self) -> dict[str, Path]:
        return {s: self.root / f"{s}.parquet" for s in PROCESSED_SPLITS}

    def available(self) -> bool:
        return all(p.is_file() for p in self._files().values())

    def load(self) -> pd.DataFrame:
        files = self._files()
        missing = [str(p) for p in files.values() if not p.is_file()]
        if missing:
            raise DatasetError(
                f"processed dataset '{self.dataset}' not found: {missing}. Run notebooks 00 → 02 first, "
                "or set FRAUDSHIELD_DATA_SOURCE=synthetic.", detail={"missing": missing})
        parts = []
        for split, path in files.items():
            part = pd.read_parquet(path)
            part["split"] = SPLIT_MAP[split]          # file name is the source of truth
            parts.append(part)
        df = pd.concat(parts, ignore_index=True)
        if "amount" in df.columns:                    # source-currency amount; keep it under a clear name
            df = df.rename(columns={"amount": "amount_original"})
        suspicious = df["is_suspicious"].astype(bool)
        df = df.assign(
            sender=df["src_acct"], receiver=df["dst_acct"], amount=df["amount_base"].astype(float),
            timestamp=pd.to_datetime(df["ts"], utc=True).dt.tz_convert(None),
            is_suspicious=suspicious,
            scenario=np.where(suspicious, df["typology"].fillna("laundering"), "normal"),
            eval_exclude=df.get("eval_exclude", pd.Series(False, index=df.index)).fillna(False).astype(bool),
            exclude_reason=df.get("exclude_reason", pd.Series(None, index=df.index, dtype=object)),
        )
        df = df.sort_values(["timestamp", "tx_id"], kind="stable").reset_index(drop=True)
        return validate_frame(df, f"{self.name}:{self.dataset}")

    def describe(self) -> dict:
        return {"source": self.name, "label": f"{self.dataset} (processed sample)", "currency": "INR",
                "synthetic": True, "location": str(self.root)}


def get_source(settings: Settings | None = None, data_dir: str | None = None) -> TransactionSource:
    """Return the configured source. ``data_dir`` overrides the synthetic CSV folder only."""
    s = settings or get_settings()
    if s.data_source == "synthetic":
        return SyntheticCsvSource(data_dir or s.data_dir, seed=s.random_seed)
    if s.data_source == "processed":
        return ProcessedParquetSource(s.processed_dir, s.processed_dataset)
    raise ConfigurationError(f"unknown FRAUDSHIELD_DATA_SOURCE '{s.data_source}' (use 'synthetic' or 'processed')")
