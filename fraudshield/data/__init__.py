
"""Data layer: synthetic dataset generation and loading."""
from .dataset import ACCTS, DEV_ACCTS, HOLD_ACCTS, build_dataset, ensure_data

__all__ = ["ACCTS", "DEV_ACCTS", "HOLD_ACCTS", "build_dataset", "ensure_data"]
