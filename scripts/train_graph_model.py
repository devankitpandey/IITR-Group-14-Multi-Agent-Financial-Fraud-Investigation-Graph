"""Train the Graph Intelligence model (plane 1) from the notebook-00 pickle.

Reads `datasets/interim/preprocessed_data.pkl` (output of
notebooks/00_data_init_preprocessing.ipynb, bundled by
scripts/notebook00_to_pickle.py), splits one dataset's canonical transactions
in time order (train / val / test by row count, ProjectFlow.md §2), trains the
GraphIntelligenceAgent, evaluates ONCE on the untouched test split, and writes
the artefact to `models/graph_intel/`:

    models/graph_intel/graph_model.joblib            model + account features
    models/graph_intel/graph_model.manifest.json     features, counts, metrics
    ml/model_cards/graph_intel_<dataset>.md          model card

Rules honoured (ProjectFlow.md §2):
- community-risk features use TRAIN-period labels only
- test rows touching train-suspicious accounts are excluded from evaluation
  (entity-disjoint), and `is_suspicious`/`typology`/`scenario_id` are never
  model inputs

Usage:
    python scripts/train_graph_model.py [--dataset amlworld] [--pickle PATH]
        [--max-train-rows 1000000] [--threshold 0.5]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fraudshield.agents.graph_model import GraphIntelligenceAgent  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PICKLE = PROJECT_ROOT / "datasets" / "interim" / "preprocessed_data.pkl"
MODEL_DIR = PROJECT_ROOT / "models" / "graph_intel"
CARD_DIR = PROJECT_ROOT / "ml" / "model_cards"


def sha256_of(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def time_split(tx: pd.DataFrame, train_frac: float = 0.70, val_frac: float = 0.15):
    """Row-count split in time order (ProjectFlow.md §2 rule 2)."""
    tx = tx.sort_values("ts").reset_index(drop=True)
    n = len(tx)
    i_train, i_val = int(n * train_frac), int(n * (train_frac + val_frac))
    return tx.iloc[:i_train], tx.iloc[i_train:i_val], tx.iloc[i_val:]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", default="amlworld",
                    choices=["amlworld", "samld", "paysim"])
    ap.add_argument("--pickle", type=Path, default=DEFAULT_PICKLE)
    ap.add_argument("--max-train-rows", type=int, default=1_000_000)
    ap.add_argument("--threshold", type=float, default=0.50)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    print(f"[1/5] Loading {args.pickle} ...")
    pickle_hash = sha256_of(args.pickle)
    with args.pickle.open("rb") as f:
        bundle = pickle.load(f)
    tx = bundle["canonical"][args.dataset]
    del bundle
    # normalize dtypes for pandas (parquet round-trip uses nullable/pyarrow types)
    tx = tx.assign(
        ts=pd.to_datetime(tx["ts"]),
        amount_base=tx["amount_base"].astype(float),
        is_suspicious=tx["is_suspicious"].astype(bool),
    )
    print(f"      {args.dataset}: {len(tx):,} rows, "
          f"{int(tx['is_suspicious'].sum()):,} suspicious")

    print("[2/5] Time-ordered train/val/test split (70/15/15) ...")
    train, val, test = time_split(tx)
    del tx
    train_bad = set(train.loc[train["is_suspicious"], "src_acct"]) | \
        set(train.loc[train["is_suspicious"], "dst_acct"])
    # entity-disjoint: exclude test rows touching accounts already labelled in train
    mask = test["src_acct"].isin(train_bad) | test["dst_acct"].isin(train_bad)
    print(f"      train {len(train):,} | val {len(val):,} | test {len(test):,} "
          f"({int(mask.sum()):,} test rows excluded as entity-overlap)")
    test_eval = test[~mask]

    print("[3/5] Fitting GraphIntelligenceAgent "
          f"(max {args.max_train_rows:,} train rows) ...")
    agent = GraphIntelligenceAgent(flag_threshold=args.threshold, seed=args.seed)
    agent.fit(train, val_tx=val, train_suspicious_accounts=train_bad,
              max_train_rows=args.max_train_rows)

    print("[4/5] Evaluating ONCE on the held-out test split ...")
    scored = agent.score(test_eval)
    y = test_eval["is_suspicious"].astype(int).to_numpy()
    s = scored["graph_score"].to_numpy()
    # Rank-based operating point (precision/recall@k): flag the top `flag_rate`
    # of test scores. Absolute val thresholds do not transfer to unseen accounts.
    k = max(1, int(len(s) * agent.flag_rate))
    top = np.argpartition(-s, k - 1)[:k]
    tp = int(y[top].sum())
    metrics = {
        "test_rows": int(len(test_eval)),
        "test_positives": int(y.sum()),
        "pr_auc": float(average_precision_score(y, s)),
        "precision_at_flag_rate": float(tp / k),
        "recall_at_flag_rate": float(tp / max(int(y.sum()), 1)),
        "flag_rate": agent.flag_rate,
        "val_tuned_threshold_reference": agent.threshold,
    }
    for k, v in metrics.items():
        print(f"      {k}: {v}")

    print("[5/5] Saving artefact ...")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    CARD_DIR.mkdir(parents=True, exist_ok=True)
    model_path = agent.save(MODEL_DIR / "graph_model.joblib")
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset": args.dataset,
        "source_pickle": str(args.pickle),
        "source_pickle_sha256": pickle_hash,
        "split": "time-ordered row count 70/15/15; entity-disjoint test",
        "train_suspicious_accounts": len(train_bad),
        **agent.manifest, **metrics,
    }
    model_path.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    card = CARD_DIR / f"graph_intel_{args.dataset}.md"
    card.write_text(f"""# Model card — Graph Intelligence ({args.dataset})

- **Artefact:** `{model_path.relative_to(PROJECT_ROOT)}` (HistGradientBoosting on graph features)
- **Trained:** {manifest['created_at']} from `{args.pickle.name}` (sha256 `{pickle_hash[:16]}…`)
- **Data:** notebook-00 canonical transactions, time-ordered 70/15/15 split; test is
  entity-disjoint from train-suspicious accounts ({len(train_bad):,} excluded accounts)
- **Features:** {len(agent.manifest['features'])} graph/behavioural features
  (fan-in/out, pass-through, community risk from train labels only); labels never used as inputs
- **Train rows:** {agent.manifest['train_rows']:,} ({agent.manifest['train_positives']:,} positive)
- **Test PR-AUC:** {metrics['pr_auc']:.4f} | recall@top-{agent.flag_rate:.1%}: {metrics['recall_at_flag_rate']:.4f} |
  precision@top-{agent.flag_rate:.1%}: {metrics['precision_at_flag_rate']:.4f}
- **Use:** loaded by the Supervisor's Graph Intelligence Agent for case-level account
  risk; deterministic, no LLM on the scoring path
""", encoding="utf-8")
    print(f"      model:    {model_path}")
    print(f"      manifest: {model_path.with_suffix('.manifest.json')}")
    print(f"      card:     {card}")
    print("Done.")


if __name__ == "__main__":
    main()
