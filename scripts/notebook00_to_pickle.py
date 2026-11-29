"""Bundle the outputs of notebooks/00_data_init_preprocessing.ipynb into one pickle file.

Reads the interim Parquet files written by the notebook (datasets/interim/) plus the
latest run manifest, and writes datasets/interim/preprocessed_data.pkl containing:

    {
        "canonical":      {dataset: pandas.DataFrame},   # clean, labelled transactions
        "account_labels": {dataset: pandas.DataFrame},   # suspicious-account lists
        "rejects":        {dataset: pandas.DataFrame},   # rows rejected by validation
        "manifest":       dict,                          # run receipt (hashes, counts, settings)
    }
"""

import json
import pickle
from pathlib import Path

import pandas as pd

DATASETS_DIR = Path(__file__).resolve().parent.parent / "datasets"
INTERIM_DIR = DATASETS_DIR / "interim"
OUT_PATH = INTERIM_DIR / "preprocessed_data.pkl"

DATASETS = ("amlworld", "samld", "paysim")


def load_group(pattern: str) -> dict[str, pd.DataFrame]:
    frames = {}
    for name in DATASETS:
        path = INTERIM_DIR / pattern.format(name=name)
        if path.exists():
            frames[name] = pd.read_parquet(path)
            print(f"  loaded {path.name}: {len(frames[name]):,} rows")
        else:
            print(f"  skipped {path.name} (not found)")
    return frames


def main() -> None:
    payload = {
        "canonical": load_group("{name}_canonical.parquet"),
        "account_labels": load_group("{name}_account_labels.parquet"),
        "rejects": load_group("rejects/{name}_rejects.parquet"),
        "manifest": None,
    }

    manifests = sorted((DATASETS_DIR / "manifests").glob("run_*.json"))
    if manifests:
        payload["manifest"] = json.loads(manifests[-1].read_text(encoding="utf-8"))
        print(f"  manifest: {manifests[-1].name}")

    with OUT_PATH.open("wb") as f:
        pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)
    size_mb = OUT_PATH.stat().st_size / 1e6
    print(f"Pickle written: {OUT_PATH} ({size_mb:,.1f} MB)")


if __name__ == "__main__":
    main()
