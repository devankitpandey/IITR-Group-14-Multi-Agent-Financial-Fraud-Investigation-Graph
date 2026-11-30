
"""Synthetic transaction dataset generator (library module).

Generates 10k transactions across 500 accounts with injected fraud
scenarios and legitimate look-alikes. Entity-level leakage control:
holdout scenarios use dedicated accounts (A501+ style partition via
seeded RNG per scenario), never shared with dev.

Previously lived in scripts/generate_data.py; moved into the package so
library code never depends on the scripts directory.
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

ACCTS = [f"A{i:03d}" for i in range(1, 501)]
DEV_ACCTS = ACCTS[:400]          # 400 dev accounts
HOLD_ACCTS = ACCTS[400:]         # 100 holdout-only accounts


def _profile(rng):
    return dict(mean=float(np.exp(rng.normal(6.0, 1.0))),
                std=float(np.exp(rng.normal(1.2, 0.4))),
                rate=float(rng.uniform(0.5, 3.0)))


def build_dataset(seed=42, n_normal=9500, n_passthrough=40, n_circular=25,
                  n_spike=35, n_lookalike=30):
    rng = np.random.default_rng(seed)
    t0 = np.datetime64("2025-01-01").astype("datetime64[s]")  # SECOND unit: +int means seconds
    days = 90
    rows = []

    def add(sender, receiver, amount, t, scenario, split):
        rows.append(dict(sender=sender, receiver=receiver,
                         amount=round(float(amount), 2), timestamp=str(t),
                         scenario=scenario, split=split))

    # ---------- normal background (dev accounts) --------------------------
    for a in DEV_ACCTS:
        p = _profile(np.random.default_rng(abs(hash(a)) % (2**32)))
        n = int(p["rate"] * days)
        ts = t0 + np.sort(rng.integers(0, days * 86400, size=n))
        for t in ts:
            b = rng.choice([x for x in DEV_ACCTS if x != a])
            add(a, b, abs(rng.normal(p["mean"], p["std"])), t, "normal", "dev")

    # ---------- holdout normal activity on holdout accounts ----------------
    for a in HOLD_ACCTS:
        p = _profile(np.random.default_rng(abs(hash(a)) % (2**32)))
        n = int(p["rate"] * days * 0.6)
        ts = t0 + np.sort(rng.integers(0, days * 86400, size=n))
        for t in ts:
            b = rng.choice([x for x in HOLD_ACCTS if x != a])
            add(a, b, abs(rng.normal(p["mean"], p["std"])), t, "normal", "holdout")

    # ---------- scenario 1: rapid pass-through -----------------------------
    for i in range(n_passthrough):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS     # 1/3 holdout
        chain = rng.choice(pool, size=4, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        amt = rng.uniform(8_000, 9_900); split = "holdout" if i % 3 == 0 else "dev"
        for j in range(3):
            add(chain[j], chain[j + 1], amt * (0.97 ** j),
                start + (j + 1) * 3600, "passthrough", split)

    # ---------- scenario 2: circular flow -----------------------------------
    for i in range(n_circular):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        ring = rng.choice(pool, size=4, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        amt = rng.uniform(5_000, 9_000); split = "holdout" if i % 3 == 0 else "dev"
        for j in range(4):                                   # closes the loop
            add(ring[j], ring[(j + 1) % 4], amt * (0.96 ** j),
                start + (j + 1) * 2 * 3600, "circular", split)

    # ---------- scenario 3: unusual spike -----------------------------------
    for i in range(n_spike):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        victim = rng.choice(pool)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        split = "holdout" if i % 3 == 0 else "dev"
        for j in range(int(rng.integers(5, 12))):
            b = rng.choice([x for x in pool if x != victim])
            add(victim, b, rng.uniform(4_000, 15_000), start + j * 900, "spike", split)

    # ---------- scenario 4: legitimate look-alikes --------------------------
    for i in range(n_lookalike):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        a, landlord = rng.choice(pool, size=2, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        split = "holdout" if i % 3 == 0 else "dev"
        # salary in, rent out quickly — fast & large but one-hop, recurring purpose
        add("PAYROLL", a, rng.uniform(5_000, 8_000), start, "lookalike", split)
        add(a, landlord, rng.uniform(2_500, 4_500), start + 7200, "lookalike", split)

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    df.insert(0, "tx_id", [f"TX{i:05d}" for i in range(1, len(df) + 1)])
    return df


def ensure_data(data_dir: str = "data", seed: int = 42):
    """Return path to transactions.csv, generating it (and accounts.csv) if missing."""
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, "transactions.csv")
    if not os.path.exists(path):
        df = build_dataset(seed=seed)
        df.to_csv(path, index=False)
        accts = sorted(set(df.sender) | set(df.receiver))
        pd.DataFrame({"account_id": accts}).to_csv(
            os.path.join(data_dir, "accounts.csv"), index=False)
    return path


def main(argv=None):
    """CLI entry: python -m fraudshield.data.dataset [--out data] [--seed 42]"""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data"); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)
    df = build_dataset(seed=a.seed)
    os.makedirs(a.out, exist_ok=True)
    df.to_csv(os.path.join(a.out, "transactions.csv"), index=False)
    accts = sorted(set(df.sender) | set(df.receiver))
    pd.DataFrame({"account_id": accts}).to_csv(os.path.join(a.out, "accounts.csv"), index=False)
    print(f"wrote {len(df)} tx across {len(accts)} accounts -> {a.out}/transactions.csv")
    print(df.scenario.value_counts().to_string())


if __name__ == "__main__":
    main()
