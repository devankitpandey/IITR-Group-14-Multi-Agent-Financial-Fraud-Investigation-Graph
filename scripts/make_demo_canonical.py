"""Generate a small demo dataset (default 1,000 rows) in the notebook-00 canonical
schema, shaped like the Kaggle AMLworld data used to train the graph model.

Includes normal traffic plus a few injected laundering patterns (fan-in mule,
pass-through chain, cycle) so the Graph Intelligence Agent has something to find.

Output: data/demo_canonical.csv  (19 canonical columns, same as
datasets/interim/*_canonical.parquet but tiny — for smoke-testing only).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

CANONICAL_COLUMNS = [
    "tx_id", "ts", "ts_local", "src_acct", "dst_acct", "src_bank", "dst_bank",
    "amount", "currency", "amount_base", "amount_received", "currency_received",
    "channel", "channel_raw", "is_self", "is_suspicious", "typology",
    "scenario_id", "source_dataset",
]
BANKS = ["HDFC", "ICIC", "SBI", "AXIS", "KOTAK"]
CHANNELS = ["UPI", "IMPS", "NEFT", "RTGS"]


def _rows(rng, tx_ids, ts, src, dst, amounts, suspicious, typology, scenario):
    channels = rng.choice(CHANNELS, size=len(tx_ids))
    src_bank = rng.choice(BANKS, size=len(tx_ids))
    dst_bank = rng.choice(BANKS, size=len(tx_ids))
    amounts = np.asarray(amounts, dtype=float).round(2)
    return pd.DataFrame({
        "tx_id": tx_ids,
        "ts": ts,
        "ts_local": ts.tz_convert("Asia/Kolkata"),
        "src_acct": src, "dst_acct": dst,
        "src_bank": src_bank, "dst_bank": dst_bank,
        "amount": amounts, "currency": "INR",
        "amount_base": amounts,
        "amount_received": amounts, "currency_received": "INR",
        "channel": channels, "channel_raw": channels,
        "is_self": np.asarray(src) == np.asarray(dst),
        "is_suspicious": suspicious,
        "typology": np.where(suspicious, typology, None),
        "scenario_id": np.where(suspicious, scenario, None),
        "source_dataset": "demo_amlworld_like",
    })


def build(n: int = 1000, seed: int = 7,
          seeded_accounts: list[str] | None = None) -> pd.DataFrame:
    """seeded_accounts: real train-graph account ids to use for the laundering
    rings (MULE/HUB/CYC roles), so 2-hop/community-risk features can fire."""
    rng = np.random.default_rng(seed)
    seeded = list(seeded_accounts or [])
    mule1, mule2, hub1 = (seeded + ["MULE01", "MULE02", "HUB01"])[:3]
    cyc_nodes = (seeded[3:] + ["CYC1", "CYC2", "CYC3"])[:3] if len(seeded) > 3 \
        else ["CYC1", "CYC2", "CYC3"]
    # a few normal accounts transact with known train-suspicious accounts
    bad_partners = seeded[6:9] if len(seeded) > 6 else []
    n_normal = n - 60
    start = pd.Timestamp("2022-09-05", tz="UTC")
    ts = start + pd.to_timedelta(np.sort(rng.uniform(0, 36, n_normal)), unit="h")
    accounts = [f"ACCT{i:04d}" for i in range(1, 121)]
    normal = _rows(rng,
                   tx_ids=[f"DEMO{i:05d}" for i in range(n_normal)],
                   ts=ts,
                   src=rng.choice(accounts, n_normal),
                   dst=rng.choice(accounts, n_normal),
                   amounts=rng.lognormal(8.0, 1.0, n_normal).clip(50, 2_000_000),
                   suspicious=np.zeros(n_normal, dtype=bool),
                   typology=None, scenario=None)
    parts = [normal]
    if bad_partners:
        # normal accounts paying known train-suspicious accounts (label propagation)
        idx = rng.choice(len(normal), size=30, replace=False)
        normal.loc[idx, "dst_acct"] = rng.choice(bad_partners, size=30)
        normal["is_self"] = normal["src_acct"] == normal["dst_acct"]

    # 1) fan-in mule: 20 senders converge on one collector, which forwards to a hub
    t0 = start + pd.Timedelta(hours=12)
    fanin = _rows(rng,
                  tx_ids=[f"DEMOF{i:03d}" for i in range(20)],
                  ts=t0 + pd.to_timedelta(np.arange(20) * 3, unit="min"),
                  src=[f"ACCT{i:04d}" for i in range(1, 21)],
                  dst=[mule1] * 20,
                  amounts=rng.uniform(50_000, 90_000, 20),
                  suspicious=np.ones(20, dtype=bool), typology="fan_in", scenario="demo_ring1")
    parts.append(fanin)
    chain = _rows(rng,
                  tx_ids=[f"DEMOP{i:03d}" for i in range(20)],
                  ts=t0 + pd.Timedelta(minutes=90) + pd.to_timedelta(np.arange(20) * 2, unit="min"),
                  src=[mule1] * 10 + [mule2] * 10,
                  dst=[mule2] * 10 + [hub1] * 10,
                  amounts=rng.uniform(40_000, 85_000, 20),
                  suspicious=np.ones(20, dtype=bool), typology="fan_out", scenario="demo_ring1")
    parts.append(chain)

    # 2) circular flow: A -> B -> C -> A, amounts decaying slightly
    cyc_ts = start + pd.Timedelta(hours=24) + pd.to_timedelta(np.arange(20) * 5, unit="min")
    nodes = cyc_nodes
    cyc = _rows(rng,
                tx_ids=[f"DEMOC{i:03d}" for i in range(20)],
                ts=cyc_ts,
                src=[nodes[i % 3] for i in range(20)],
                dst=[nodes[(i + 1) % 3] for i in range(20)],
                amounts=100_000 * (0.98 ** np.arange(20)),
                suspicious=np.ones(20, dtype=bool), typology="cycle", scenario="demo_ring2")
    parts.append(cyc)

    df = pd.concat(parts, ignore_index=True).sort_values("ts").reset_index(drop=True)
    return df[CANONICAL_COLUMNS]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=Path("data/demo_canonical.csv"))
    ap.add_argument("--seeded", action="store_true",
                    help="seed ring accounts with real train-suspicious account ids "
                         "from models/graph_intel/graph_model.joblib so community-risk "
                         "features can fire")
    args = ap.parse_args()
    seeded_accounts = None
    if args.seeded:
        import joblib
        blob = joblib.load("models/graph_intel/graph_model.joblib")
        feats = blob["account_features"]
        suspicious = sorted(blob["train_suspicious"])
        candidates = feats.loc[feats.index.isin(suspicious)]
        seeded_accounts = list(candidates.sort_values("degree", ascending=False)
                               .index[:9])
        print(f"Seeded with train-suspicious accounts: {seeded_accounts}")
    df = build(args.n, args.seed, seeded_accounts)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"Wrote {len(df):,} rows to {args.out} "
          f"({int(df['is_suspicious'].sum())} suspicious, "
          f"{df['src_acct'].nunique() + df['dst_acct'].nunique()} accounts)")
    # companion file in the app's upload schema (streamlit sidebar → upload CSV)
    app_out = args.out.with_name(args.out.stem.replace("canonical", "transactions_app") + ".csv")
    df.assign(
        sender=df["src_acct"], receiver=df["dst_acct"], amount=df["amount_base"],
        timestamp=df["ts"].dt.tz_convert(None),
        scenario=df["typology"].fillna("normal"), split="holdout",
    )[["tx_id", "sender", "receiver", "amount", "timestamp", "scenario", "split"]
     ].to_csv(app_out, index=False)
    print(f"Wrote app-upload version to {app_out}")


if __name__ == "__main__":
    main()
