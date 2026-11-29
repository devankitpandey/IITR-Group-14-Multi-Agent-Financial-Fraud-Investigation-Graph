"""Generate an Indian-context synthetic dataset (accounts.csv / transactions.csv).

Same schema as the original generator (fraudshield/data/dataset.py):
  transactions.csv: tx_id, sender, receiver, amount, timestamp, scenario, split
  accounts.csv:     account_id, holder_name

Indian flavor: bank-style account IDs (SBIN/HDFC/ICIC/AXIS/PNB prefixes),
Indian holder names, and INR amounts (larger magnitudes than USD). Same
fraud scenarios are injected with the same dev/holdout leakage control.

Run:  python scripts/generate_indian_data.py [--out data] [--seed 42]
"""
from __future__ import annotations
import argparse
import os
import numpy as np
import pandas as pd

BANKS = ["SBIN", "HDFC", "ICIC", "AXIS", "PNB", "KKBK", "YESB", "UBIN"]

FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Sai", "Reyansh", "Krishna",
         "Ishaan", "Rohan", "Kabir", "Ananya", "Diya", "Aadhya", "Myra",
         "Sara", "Ira", "Priya", "Riya", "Kavya", "Anika", "Navya",
         "Suresh", "Ramesh", "Mahesh", "Lakshmi", "Sunita", "Geeta",
         "Vikram", "Rajesh", "Pooja", "Neha", "Amit", "Sneha", "Karan"]
LAST = ["Sharma", "Patel", "Singh", "Kumar", "Gupta", "Mehta", "Shah",
        "Reddy", "Nair", "Iyer", "Das", "Bose", "Chopra", "Malhotra",
        "Verma", "Joshi", "Desai", "Kulkarni", "Pillai", "Rao"]

N_ACCTS = 500
DEV_N, HOLD_N = 400, 100


def make_accounts(rng) -> pd.DataFrame:
    rows = []
    for i in range(N_ACCTS):
        bank = BANKS[i % len(BANKS)]
        acct = f"{bank}{i + 1:08d}"          # e.g. SBIN00000042
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        rows.append({"account_id": acct, "holder_name": name})
    return pd.DataFrame(rows)


def _profile(rng):
    return dict(mean=float(np.exp(rng.normal(8.2, 0.9))),      # ~₹3–4k typical
                std=float(np.exp(rng.normal(1.2, 0.4))),
                rate=float(rng.uniform(0.5, 3.0)))


def build(seed=42, n_normal=9500, n_passthrough=40, n_circular=25,
          n_spike=35, n_lookalike=30) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    accts_df = make_accounts(rng)
    ACCTS = accts_df["account_id"].tolist()
    DEV_ACCTS, HOLD_ACCTS = ACCTS[:DEV_N], ACCTS[DEV_N:]
    t0 = np.datetime64("2025-01-01").astype("datetime64[s]")
    days = 90
    rows = []

    def add(sender, receiver, amount, t, scenario, split):
        rows.append(dict(sender=sender, receiver=receiver,
                         amount=round(float(amount), 2), timestamp=str(t),
                         scenario=scenario, split=split))

    for a in DEV_ACCTS:
        p = _profile(np.random.default_rng(abs(hash(a)) % (2**32)))
        n = int(p["rate"] * days)
        ts = t0 + np.sort(rng.integers(0, days * 86400, size=n))
        for t in ts:
            b = rng.choice([x for x in DEV_ACCTS if x != a])
            add(a, b, abs(rng.normal(p["mean"], p["std"])), t, "normal", "dev")

    for a in HOLD_ACCTS:
        p = _profile(np.random.default_rng(abs(hash(a)) % (2**32)))
        n = int(p["rate"] * days * 0.6)
        ts = t0 + np.sort(rng.integers(0, days * 86400, size=n))
        for t in ts:
            b = rng.choice([x for x in HOLD_ACCTS if x != a])
            add(a, b, abs(rng.normal(p["mean"], p["std"])), t, "normal", "holdout")

    # scenario 1: rapid pass-through (₹6–8 lakh hops, ~1h apart)
    for i in range(n_passthrough):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        chain = rng.choice(pool, size=4, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        amt = rng.uniform(600_000, 790_000)
        split = "holdout" if i % 3 == 0 else "dev"
        for j in range(3):
            add(chain[j], chain[j + 1], amt * (0.97 ** j),
                start + (j + 1) * 3600, "passthrough", split)

    # scenario 2: circular flow
    for i in range(n_circular):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        ring = rng.choice(pool, size=4, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        amt = rng.uniform(400_000, 720_000)
        split = "holdout" if i % 3 == 0 else "dev"
        for j in range(4):
            add(ring[j], ring[(j + 1) % 4], amt * (0.96 ** j),
                start + (j + 1) * 2 * 3600, "circular", split)

    # scenario 3: unusual spike (₹3–12 lakh bursts, 15 min apart)
    for i in range(n_spike):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        victim = rng.choice(pool)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        split = "holdout" if i % 3 == 0 else "dev"
        for j in range(int(rng.integers(5, 12))):
            b = rng.choice([x for x in pool if x != victim])
            add(victim, b, rng.uniform(300_000, 1_200_000), start + j * 900, "spike", split)

    # scenario 4: legitimate look-alikes (salary in, rent out — fast but one-hop)
    for i in range(n_lookalike):
        pool = HOLD_ACCTS if i % 3 == 0 else DEV_ACCTS
        a, landlord = rng.choice(pool, size=2, replace=False)
        start = t0 + rng.integers(10 * 86400, (days - 1) * 86400)
        split = "holdout" if i % 3 == 0 else "dev"
        add("SALARY", a, rng.uniform(450_000, 660_000), start, "lookalike", split)
        add(a, landlord, rng.uniform(180_000, 370_000), start + 7200, "lookalike", split)

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    df.insert(0, "tx_id", [f"TX{i:05d}" for i in range(1, len(df) + 1)])
    return df, accts_df


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    df, accts = build(seed=a.seed)
    df.to_csv(os.path.join(a.out, "transactions_indian.csv"), index=False)
    accts.to_csv(os.path.join(a.out, "accounts_indian.csv"), index=False)
    print(f"wrote {len(df)} tx across {len(accts)} accounts -> {a.out}")
    print(df.scenario.value_counts().to_string())


if __name__ == "__main__":
    main()
