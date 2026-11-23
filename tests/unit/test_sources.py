"""Unit tests for the transaction data sources (step 2.3 dataset adapter)."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from fraudshield.core.config import Settings
from fraudshield.core.exceptions import ConfigurationError, DatasetError
from fraudshield.core.formatting import format_inr, format_inr_compact
from fraudshield.data.sources import (ALIAS_COLUMNS, CANONICAL_COLUMNS, ProcessedParquetSource,
                                      SyntheticCsvSource, get_source)

T0 = datetime(2022, 9, 1, tzinfo=timezone.utc)


def _rows(split, start, n_normal=4):
    """A few canonical rows (shape of notebook 02 output) for one split."""
    rows = [dict(tx_id=f"aml_{split}{i:010x}", ts=start + timedelta(minutes=i), src_acct=f"1:A{i}",
                 dst_acct=f"2:B{i}", amount=100.0 + i, currency="USD", amount_base=8400.0 + i,
                 is_suspicious=False, typology=None, scenario_id=None, source_dataset="amlworld",
                 eval_exclude=False, exclude_reason=None)
            for i in range(n_normal)]
    rows.append(dict(tx_id=f"inj_{split}payroll00", ts=start + timedelta(hours=1), src_acct="1:P",
                     dst_acct="2:E", amount=500.0, currency="USD", amount_base=42000.0, is_suspicious=False,
                     typology="payroll", scenario_id=f"inj_{split}_payroll_000", source_dataset="injected",
                     eval_exclude=False, exclude_reason=None))
    rows.append(dict(tx_id=f"aml_{split}laund0001", ts=start + timedelta(hours=2), src_acct="1:M",
                     dst_acct="2:N", amount=9000.0, currency="USD", amount_base=756000.0, is_suspicious=True,
                     typology=None, scenario_id=None, source_dataset="amlworld",
                     eval_exclude=split == "test", exclude_reason="known_bad_account" if split == "test" else None))
    return pd.DataFrame(rows)


@pytest.fixture
def processed_dir(tmp_path):
    root = tmp_path / "processed" / "amlworld"
    root.mkdir(parents=True)
    for k, split in enumerate(["train", "val", "test"]):
        _rows(split, T0 + timedelta(days=k)).to_parquet(root / f"{split}.parquet", index=False)
    return tmp_path / "processed"


def test_processed_source_maps_to_internal_frame(processed_dir):
    df = ProcessedParquetSource(str(processed_dir), "amlworld").load()
    assert set(ALIAS_COLUMNS + CANONICAL_COLUMNS) <= set(df.columns)
    assert df["split"].value_counts().to_dict() == {"dev": 6, "val": 6, "holdout": 6}
    assert (df["sender"] == df["src_acct"]).all() and (df["receiver"] == df["dst_acct"]).all()
    assert (df["amount"] == df["amount_base"]).all()            # INR is the working amount
    assert "amount_original" in df.columns                     # source-currency amount kept
    assert df["timestamp"].dt.tz is None                       # naive UTC for the agents
    assert df["timestamp"].iloc[0] == pd.Timestamp("2022-09-01 00:00:00")
    assert df["timestamp"].is_monotonic_increasing


def test_processed_source_labels_and_lookalikes(processed_dir):
    df = ProcessedParquetSource(str(processed_dir), "amlworld").load()
    payroll = df[df["typology"] == "payroll"]
    assert (payroll["scenario"] == "normal").all() and not payroll["is_suspicious"].any()
    laund = df[df["is_suspicious"]]
    assert (laund["scenario"] == "laundering").all()           # suspicious without a type
    assert ((df["scenario"] != "normal") == df["is_suspicious"]).all()
    assert df.loc[df["split"] == "holdout", "eval_exclude"].sum() == 1
    assert df.loc[df["split"] != "holdout", "eval_exclude"].sum() == 0


def test_processed_source_missing_files_explains_fix(tmp_path):
    src = ProcessedParquetSource(str(tmp_path), "amlworld")
    assert not src.available()
    with pytest.raises(DatasetError, match="notebooks 00"):
        src.load()


def test_processed_source_rejects_duplicate_ids(processed_dir):
    path = processed_dir / "amlworld" / "val.parquet"
    part = pd.read_parquet(path)
    part.loc[1, "tx_id"] = part.loc[0, "tx_id"]
    part.to_parquet(path, index=False)
    with pytest.raises(DatasetError, match="duplicate tx_id"):
        ProcessedParquetSource(str(processed_dir), "amlworld").load()


def test_synthetic_source_has_canonical_aliases():
    df = SyntheticCsvSource("data", seed=42).load()
    assert set(ALIAS_COLUMNS + CANONICAL_COLUMNS) <= set(df.columns)
    assert ((df["scenario"] != "normal") == df["is_suspicious"]).all()
    assert not df["eval_exclude"].any()
    assert {"dev", "holdout"} <= set(df["split"])


def test_get_source_follows_settings(processed_dir):
    assert isinstance(get_source(Settings(data_source="synthetic")), SyntheticCsvSource)
    src = get_source(Settings(data_source="processed", processed_dir=str(processed_dir)))
    assert isinstance(src, ProcessedParquetSource) and src.available()
    bad = Settings.model_construct(data_source="bogus")
    with pytest.raises(ConfigurationError):
        get_source(bad)


def test_inr_formatting_uses_indian_grouping():
    assert format_inr(1234567.5) == "₹12,34,568"
    assert format_inr(999) == "₹999"
    assert format_inr(-12345678, 2) == "-₹1,23,45,678.00"
    assert format_inr_compact(12_500_000) == "₹1.25 Cr"
    assert format_inr_compact(430_000) == "₹4.30 L"
