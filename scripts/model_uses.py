"""Sample uses of the scikit-learn detection models trained in notebooks/03b_train_evaluate_sklearn.ipynb.

    python scripts/model_uses.py                # run every example
    python scripts/model_uses.py --example 3    # run one example
    python scripts/model_uses.py --list         # list the examples

Examples
    1  Load the models and their metadata
    2  Score a batch of payments (the whole test set) and count alerts
    3  Score one incoming payment (real-time style) and time it
    4  Reason codes: why was this payment flagged?
    5  What-if analysis: change one clue and re-score
    6  Compare the three models on the same payments
    7  Build an analyst alert queue, grouped by sender account
    8  Choose a different alert budget (threshold trade-off)
    9  Payments with missing or unknown values
    10 Save alerts to CSV for hand-off

Needs the files written by notebook 03b:
    datasets/models/amlworld/sklearn/{hgb_ml_graph,hgb_ml,logreg}.pkl + model_meta.json
    datasets/processed/amlworld/test.parquet + feature_list.json

Security: a .pkl file runs Python code when loaded. Only load model files you produced yourself, with the
scikit-learn version recorded in model_meta.json.
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import sklearn

ROOT = Path(__file__).resolve().parents[1]
DATASETS_DIR = Path(os.environ.get("FRAUDSHIELD_DATASETS_DIR", ROOT / "datasets"))
MODEL_DIR = DATASETS_DIR / "models" / "amlworld" / "sklearn"
PROC_DIR = DATASETS_DIR / "processed" / "amlworld"

BEST = "C · ML + graph"
SHOW_COLS = ["tx_id", "src_acct", "dst_acct", "amount_base", "channel", "typology", "is_suspicious"]


# --------------------------------------------------------------------------------------------- helpers
@dataclass
class System:
    name: str
    model: object
    features: list[str]
    threshold: float


class Detector:
    """Loads the pickled models once and turns raw rows into model inputs."""

    def __init__(self, model_dir: Path = MODEL_DIR):
        meta_path = model_dir / "model_meta.json"
        if not meta_path.exists():
            sys.exit(f"{meta_path} not found — run notebooks/03b_train_evaluate_sklearn.ipynb first")
        self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if self.meta.get("sklearn_version") != sklearn.__version__:
            print(f"⚠ models were saved with scikit-learn {self.meta.get('sklearn_version')}, "
                  f"this is {sklearn.__version__}: scores may differ or loading may fail")
        self.categories: dict[str, list[str]] = self.meta["categories"]
        self.systems: dict[str, System] = {}
        for name, info in self.meta["systems"].items():
            with open(model_dir / info["file"], "rb") as f:
                model = pickle.load(f)
            self.systems[name] = System(name, model, info["features"], float(info["threshold"]))
        desc = json.loads((PROC_DIR / "feature_list.json").read_text(encoding="utf-8"))
        self.describe = {f["name"]: f["description"] for f in desc}
        # The first predict call pays a one-off start-up cost (thread pool, ~1-3 s). Pay it here, once,
        # so request latency is not affected (do the same at service start-up in production).
        for name in self.systems:
            self.score({}, name)

    def to_X(self, rows: pd.DataFrame | pl.DataFrame | dict | list[dict], features: list[str]) -> pd.DataFrame:
        """Same preparation as notebook 03b: numbers as float, categories with the train category list,
        missing columns/values left empty (the boosted trees handle NaN natively)."""
        if isinstance(rows, dict):
            rows = [rows]
        if isinstance(rows, list):
            rows = pl.DataFrame(rows, infer_schema_length=None)
        if isinstance(rows, pd.DataFrame):
            rows = pl.from_pandas(rows)
        out = {}
        for c in features:
            if c not in rows.columns:
                out[c] = (pd.Categorical([None] * rows.height, categories=self.categories[c]) if c in self.categories
                          else np.full(rows.height, np.nan))
            elif c in self.categories:
                known = set(self.categories[c])          # values not seen in train → missing
                vals = [v if v in known else None for v in rows[c].cast(pl.String).to_list()]
                out[c] = pd.Categorical(vals, categories=self.categories[c])
            else:
                out[c] = rows[c].cast(pl.Float64, strict=False).to_numpy()
        return pd.DataFrame(out)

    def score(self, rows, system: str = BEST) -> np.ndarray:
        s = self.systems[system]
        return s.model.predict_proba(self.to_X(rows, s.features))[:, 1]

    def alert(self, rows, system: str = BEST) -> np.ndarray:
        return self.score(rows, system) > self.systems[system].threshold

    def reason_codes(self, row, k: int = 3, system: str = BEST, baseline: dict | None = None) -> list[dict]:
        """Occlusion reason codes: how much the log-odds drop when each clue is set to a typical value."""
        s = self.systems[system]
        x = self.to_X(row, s.features).iloc[[0]]
        baseline = baseline or self.baseline(system)
        base_logit = float(s.model.decision_function(x)[0])
        variants = pd.concat([x] * len(s.features), ignore_index=True)
        for j, c in enumerate(s.features):
            variants.loc[j, c] = baseline[c]
        for c in self.categories:
            if c in variants:
                variants[c] = pd.Categorical(variants[c], categories=self.categories[c])
        drops = base_logit - s.model.decision_function(variants)
        top = np.argsort(-drops)[:k]
        return [{"feature": s.features[j], "value": x.iloc[0][s.features[j]], "push": round(float(drops[j]), 2),
                 "meaning": self.describe.get(s.features[j], "")} for j in top]

    _baselines: dict = {}

    def baseline(self, system: str = BEST) -> dict:
        """Typical value per clue (train median / most common category), computed once."""
        if system not in self._baselines:
            s = self.systems[system]
            train = self.to_X(pl.read_parquet(PROC_DIR / "train.parquet"), s.features)
            self._baselines[system] = {c: (train[c].mode().iloc[0] if c in self.categories else train[c].median())
                                       for c in s.features}
        return self._baselines[system]


def load_test() -> pl.DataFrame:
    """Scored test rows (the same rows notebook 03b evaluates)."""
    return pl.read_parquet(PROC_DIR / "test.parquet").filter(~pl.col("eval_exclude"))


def header(n: int, title: str) -> None:
    print(f"\n{'=' * 100}\nExample {n} · {title}\n{'=' * 100}")


def inr(x: float) -> str:
    return f"₹{x:,.0f}"


# --------------------------------------------------------------------------------------------- examples
def ex1_load(det: Detector, test: pl.DataFrame) -> None:
    header(1, "Load the models and their metadata")
    print(f"model folder : {MODEL_DIR}")
    print(f"trained with : scikit-learn {det.meta['sklearn_version']} | run {det.meta['run_id']} | "
          f"alert budget {det.meta['target_fpr']:.0%} of normal payments")
    for s in det.systems.values():
        print(f"  {s.name:15s} {type(s.model).__name__:32s} {len(s.features):2d} features | alarm if score > {s.threshold:.4f}")
    print(f"categories   : { {k: len(v) for k, v in det.categories.items()} } values known from train")


def ex2_batch(det: Detector, test: pl.DataFrame) -> None:
    header(2, "Score a batch of payments and count alerts")
    t0 = time.perf_counter()
    scores = det.score(test)
    took = time.perf_counter() - t0
    alerts = scores > det.systems[BEST].threshold
    y = test["is_suspicious"].to_numpy()
    print(f"scored {len(scores):,} payments in {took * 1000:.0f} ms ({took / len(scores) * 1e6:.1f} µs each)")
    print(f"alerts: {alerts.sum():,} ({alerts.mean():.1%}) | of which truly laundering: {(alerts & y).sum():,} "
          f"| laundering missed: {(~alerts & y).sum():,}")
    print("score distribution:", {f"p{q}": round(float(np.percentile(scores, q)), 4) for q in (50, 90, 99, 99.9)})


def ex3_single(det: Detector, test: pl.DataFrame) -> None:
    header(3, "Score one incoming payment (real-time style)")
    # In production the feature service would build this dict; here we take one test row as a stand-in.
    payment = test.filter(pl.col("is_suspicious")).row(0, named=True)
    features = {c: payment[c] for c in det.systems[BEST].features}
    times = []
    for _ in range(50):
        t0 = time.perf_counter()
        score = float(det.score(features)[0])
        times.append((time.perf_counter() - t0) * 1000)
    s = det.systems[BEST]
    print(f"payment {payment['tx_id']}: {payment['src_acct']} → {payment['dst_acct']}, {inr(payment['amount_base'])} "
          f"via {payment['channel']}")
    print(f"score {score:.4f} → {'🚨 ALERT' if score > s.threshold else 'ok'} (threshold {s.threshold:.4f})")
    print(f"latency over 50 calls: median {np.median(times):.1f} ms, max {max(times):.1f} ms (target < 200 ms)")


def ex4_reasons(det: Detector, test: pl.DataFrame) -> None:
    header(4, "Reason codes: why was this payment flagged?")
    scores = det.score(test)
    for i in np.argsort(-scores)[:3]:
        row = test.row(int(i), named=True)
        print(f"\n▸ {row['tx_id']} | score {scores[i]:.3f} | laundering in data: {row['is_suspicious']} | type: {row['typology']}")
        for k, r in enumerate(det.reason_codes(row), 1):
            print(f"   {k}. {r['feature']} = {r['value']}  (+{r['push']} log-odds) — {r['meaning']}")


def ex5_what_if(det: Detector, test: pl.DataFrame) -> None:
    header(5, "What-if analysis: change one clue and re-score")
    scores = det.score(test)
    row = test.row(int(np.argmax(scores)), named=True)
    base = {c: row[c] for c in det.systems[BEST].features}
    scenarios = {
        "as observed": {},
        "known payee (new_counterparty = 0)": {"new_counterparty": 0},
        "amount ÷ 100": {"log_amount": float(np.log1p(np.expm1(base["log_amount"]) / 100))},
        "old sender account (2 years)": {"src_account_age_days": 730},
        "no community risk": {"src_community_risk": 0.0, "dst_community_risk": 0.0},
    }
    print(f"payment {row['tx_id']} ({inr(row['amount_base'])}, type {row['typology']})")
    for label, change in scenarios.items():
        sc = float(det.score({**base, **change})[0])
        flag = "🚨" if sc > det.systems[BEST].threshold else "  "
        print(f"  {flag} {label:38s} score {sc:.4f}")
    print("→ shows how much the decision hinges on the first-time-payee clue (see the shortcut check in 03b, step 7.2)")


def ex6_compare(det: Detector, test: pl.DataFrame) -> None:
    header(6, "Compare the three models on the same payments")
    y = test["is_suspicious"].to_numpy()
    alerts = {name: det.alert(test, name) for name in det.systems}
    for name, a in alerts.items():
        print(f"  {name:15s} alerts {a.sum():4d} | caught {(a & y).sum():3d}/{y.sum()} laundering | false alarms {(a & ~y).sum():3d}")
    b, c = alerts["B · ML"], alerts[BEST]
    print(f"B and C agree on {(b == c).mean():.1%} of payments; only C flags {(c & ~b).sum()}, only B flags {(b & ~c).sum()}")
    only_c = np.flatnonzero(c & ~b & y)
    if len(only_c):
        print("laundering caught only thanks to the graph clues (C):")
        print(test[only_c[:5].tolist()].select(SHOW_COLS))


def ex7_queue(det: Detector, test: pl.DataFrame, top: int = 10) -> None:
    header(7, "Analyst alert queue, grouped by sender account")
    s = det.systems[BEST]
    q = (test.with_columns(score=pl.Series(det.score(test)))
         .filter(pl.col("score") > s.threshold)
         .group_by("src_acct")
         .agg(alerts=pl.len(), max_score=pl.col("score").max().round(3),
              total_inr=pl.col("amount_base").sum().round(0).cast(pl.Int64),
              receivers=pl.col("dst_acct").n_unique(), confirmed=pl.col("is_suspicious").sum())
         .with_columns(priority=(pl.col("max_score") * pl.col("alerts").log1p()).round(3))
         .sort("priority", descending=True))
    print(f"{q.height} sender accounts with at least one alert; top {top} cases for review "
          f"(priority = max score × log(1 + number of alerts)):")
    with pl.Config(tbl_rows=top, tbl_cols=10, fmt_str_lengths=30):
        print(q.head(top))


def ex8_budget(det: Detector, test: pl.DataFrame) -> None:
    header(8, "Choose a different alert budget (threshold trade-off)")
    val = pl.read_parquet(PROC_DIR / "val.parquet").filter(~pl.col("eval_exclude"))
    val_normal = det.score(val)[~val["is_suspicious"].to_numpy()]
    sc, y = det.score(test), test["is_suspicious"].to_numpy()
    print("budget is set on validation normal payments, then measured on test:")
    print(f"  {'budget':>7s} {'threshold':>10s} {'alerts':>7s} {'recall':>7s} {'precision':>9s}")
    for budget in (0.001, 0.005, 0.01, 0.02, 0.05):
        thr = float(np.quantile(val_normal, 1 - budget, method="higher"))
        a = sc > thr
        prec = (a & y).sum() / a.sum() if a.sum() else float("nan")
        print(f"  {budget:>7.1%} {thr:>10.4f} {a.sum():>7d} {(a & y).sum() / y.sum():>7.1%} {prec:>9.1%}")
    print(f"(the saved threshold {det.systems[BEST].threshold:.4f} corresponds to the 1 % budget)")


def ex9_missing(det: Detector, test: pl.DataFrame) -> None:
    header(9, "Payments with missing or unknown values")
    row = test.filter(pl.col("is_suspicious")).row(0, named=True)
    full = {c: row[c] for c in det.systems[BEST].features}
    graph = [c for c in full if any(k in c for k in ("pagerank", "community", "cycle", "pass_through_flag", "mule"))]
    cases = {
        "complete": full,
        "graph clues not computed yet": {k: v for k, v in full.items() if k not in graph},
        "unknown channel 'CRYPTO'": {**full, "channel": "CRYPTO"},
        "only amount + first-time payee": {"log_amount": full["log_amount"], "new_counterparty": full["new_counterparty"]},
    }
    for label, feats in cases.items():
        print(f"  {label:34s} {len(feats):2d} clues given → score {float(det.score(feats)[0]):.4f}")
    print("→ missing clues become NaN and unknown categories are treated as 'not seen in train'; the model still scores,"
          " but with less evidence")


def ex10_export(det: Detector, test: pl.DataFrame, out: Path | None = None) -> None:
    header(10, "Save alerts to CSV for hand-off")
    out = out or ROOT / "datasets" / "exports" / "sklearn_alerts_test.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    scores = det.score(test)
    alerts = (test.with_columns(score=pl.Series(scores).round(4))
              .filter(pl.col("score") > det.systems[BEST].threshold)
              .sort("score", descending=True)
              .select("tx_id", "ts", "src_acct", "dst_acct", "amount_base", "channel", "score"))
    top = [", ".join(f"{r['feature']}(+{r['push']})" for r in det.reason_codes(test.filter(pl.col("tx_id") == t).row(0, named=True)))
           for t in alerts["tx_id"].head(20)]
    alerts = alerts.with_columns(reasons=pl.Series(top + [""] * (alerts.height - len(top))))
    alerts.write_csv(out)
    print(f"wrote {alerts.height} alerts → {out} (reason codes filled for the top 20)")
    print(alerts.head(5))


EXAMPLES = {1: ex1_load, 2: ex2_batch, 3: ex3_single, 4: ex4_reasons, 5: ex5_what_if,
            6: ex6_compare, 7: ex7_queue, 8: ex8_budget, 9: ex9_missing, 10: ex10_export}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--example", type=int, choices=sorted(EXAMPLES), help="run only this example")
    ap.add_argument("--list", action="store_true", help="list the examples and exit")
    args = ap.parse_args()
    if args.list:
        for n, fn in EXAMPLES.items():
            print(f"{n:2d}  {fn.__name__}")
        return
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")      # ₹ and emoji on Windows consoles
    det, test = Detector(), load_test()
    for n in ([args.example] if args.example else EXAMPLES):
        EXAMPLES[n](det, test)


if __name__ == "__main__":
    main()
