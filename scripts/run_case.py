
"""Run a single case end-to-end: python scripts/run_case.py [--case N]

Case seeds are chosen from the highest-scoring holdout transactions so the
demo shows the full graph + RAG + critic loop.
"""
from __future__ import annotations
import argparse
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _ROOT)

import pandas as pd

from fraudshield.core.logging import setup_logging
from fraudshield.services.investigation import InvestigationService, load_data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", type=int, default=7)
    ap.add_argument("--data", default=None,
                    help="synthetic CSV folder (default: settings). The source itself is chosen by "
                         "FRAUDSHIELD_DATA_SOURCE=synthetic|processed")
    args = ap.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    setup_logging()

    df = load_data(args.data)
    hold = df[df["split"] == "holdout"]

    service = InvestigationService().fit(df)
    sup = service.supervisor
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    seeds = scored[scored["score"] >= 0.5].sort_values("score", ascending=False)
    if len(seeds) == 0:
        seeds = scored.sort_values("score", ascending=False).head(20)
    idx = args.case % len(seeds)
    seed_row = seeds.iloc[idx]

    # case context: seed + all flagged tx sharing involved accounts within 72h
    ctx, _ = service.case_context(scored, hold, seed_row["tx_id"])
    case, md, dt = service.investigate(f"FRD-{args.case:04d}", ctx, hold,
                                       label=seed_row["scenario"])
    out = service.save_report(case.case_id, md)
    print(f"case {case.case_id}  label={case.label}  priority={case.priority.value}  "
          f"retries={case.retry_count}  approved={case.critic_approved}  ({dt:.1f}s)")
    print(f"report -> {out}")
    print("\n----- report preview -----\n")
    print("\n".join(md.splitlines()[:40]))


if __name__ == "__main__":
    main()
