"""Data layer: synthetic dataset generation and pluggable transaction sources."""
from .dataset import ACCTS, DEV_ACCTS, HOLD_ACCTS, build_dataset, ensure_data
from .sources import (ProcessedParquetSource, SyntheticCsvSource, TransactionSource, get_source,
                      validate_frame)

__all__ = ["ACCTS", "DEV_ACCTS", "HOLD_ACCTS", "build_dataset", "ensure_data",
           "TransactionSource", "SyntheticCsvSource", "ProcessedParquetSource", "get_source",
           "validate_frame"]
