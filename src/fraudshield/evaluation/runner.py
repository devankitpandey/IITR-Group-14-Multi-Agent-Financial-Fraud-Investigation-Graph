
"""Evaluate System A (transaction-only), B (+graph), C (full multi-agent stack)
on the same held-out labeled scenarios. Writes reports/evaluation.json.
"""
from __future__ import annotations
import json
import os
import time

import numpy as np
import pandas as pd

from ..core.config import get_settings
from ..core.logging import get_logger
from ..agents.orchestration import get_supervisor
from ..data.sources import get_source

log = get_logger("evaluation")


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return round(p, 4), round(r, 4), round(f, 4)


def binary_metrics(y_true, y_pred):
    """Return binary classification metrics and a matrix [actual][predicted]."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    if y_true.shape != y_pred.shape:
        raise ValueError("y_true and y_pred must have the same shape")
    if not np.isin(y_true, [0, 1]).all() or not np.isin(y_pred, [0, 1]).all():
        raise ValueError("y_true and y_pred must contain only binary labels 0 and 1")

    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    p, r, f1 = prf(tp, fp, fn)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=p, recall=r, f1=f1,
                fpr=round(fp / (fp + tn), 4) if fp + tn else 0.0,
                confusion_matrix=dict(
                    labels=["normal", "suspicious"],
                    rows="actual",
                    columns="predicted",
                    values=[[tn, fp], [fn, tp]]))


def evaluate(data_dir: str = "data", reports_dir: str = "reports",
             max_cases: int = 60) -> dict:
    """Run the full A/B/C evaluation; returns the result dict and writes
    evaluation.json under reports_dir."""
    s = get_settings()
    df = get_source(s, data_dir=data_dir).load()
    train = df[df["split"] == "dev"]
    hold = df[df["split"] == "holdout"]
    # All holdout rows stay as graph/case context; only rows not marked eval_exclude are scored
    # (processed data: known-bad accounts and the sparse tail, see notebook 02 step 6).
    scored_mask = ~hold["eval_exclude"].to_numpy(dtype=bool)
    y_true = (hold["scenario"] != "normal").astype(int).values[scored_mask]

    sup = get_supervisor().fit_detector(train)
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = sup.detector.score(hold)
    # detector.score() re-sorts rows by time; align its scores back to `hold` by tx_id
    hold_score = hold["tx_id"].map(scored.set_index("tx_id")["score"]).to_numpy()
    y_a = (hold_score >= sup.s.flag_threshold).astype(int)[scored_mask]

    # --- System B: aggregate flagged tx to account-graph components ---------
    flags = sup.detector.run(hold)
    flagged_ids = {f.tx_id for f in flags}
    sub = hold[hold["tx_id"].isin(flagged_ids)]
    import networkx as nx
    G = nx.Graph()
    G.add_edges_from(zip(sub["sender"], sub["receiver"]))
    suspicious_accts = set()
    for comp in nx.connected_components(G):
        if len(comp) >= 3:                       # linked-group threshold
            suspicious_accts |= comp
    y_b = hold.apply(lambda r: int(r["sender"] in suspicious_accts or
                                   r["receiver"] in suspicious_accts), axis=1).values[scored_mask]

    # --- System C: full multi-agent investigation on flagged tx -------------
    case_rows, t_case, tokens = [], [], 0
    fl = flags if flags else list(scored.nlargest(20, "score").itertuples())
    for f in fl[:max_cases]:
        row = scored[scored["tx_id"] == f.tx_id].iloc[0]
        accts = {row["sender"], row["receiver"]}
        t0 = row["_ts"]
        ctx = hold[((hold["sender"].isin(accts)) | (hold["receiver"].isin(accts))) &
                   (hold["_ts"] - t0).abs() <= 72 * 3600]
        t_start = time.time()
        case = sup.open_case(f"FRD-{len(case_rows):04d}", ctx, label=row["scenario"])
        case = sup.investigate(case, ctx, hold)
        sup.report(case)
        t_case.append(time.time() - t_start)
        tokens += 1500 + 900 * (case.retry_count + 1)
        claims_supported = all(any(t in c for t in flagged_ids)
                               for c in case.draft_claims) if case.draft_claims else False
        case_rows.append(dict(label=row["scenario"],
            approved=case.critic_approved,
            claims_supported=claims_supported,
            evidence_complete=bool(case.evidence) and claims_supported,
            retries=case.retry_count))

    cr = pd.DataFrame(case_rows)
    res = dict(data_source=s.data_source, holdout_tx=len(hold), holdout_scored_tx=int(scored_mask.sum()),
        system_A_transaction_only=binary_metrics(y_true, y_a),
        system_B_baseline_plus_graph=binary_metrics(y_true, y_b),
        system_C_fraudshield=dict(
            cases=len(cr),
            citation_correctness=float(cr["approved"].mean()) if len(cr) else 0.0,
            evidence_completeness=float(cr["claims_supported"].mean()) if len(cr) else 0.0,
            both=float((cr["approved"] & cr["claims_supported"]).mean()) if len(cr) else 0.0,
            avg_retries=float(cr["retries"].mean()) if len(cr) else 0.0,
            avg_case_time_s=round(float(np.mean(t_case)), 3) if t_case else 0.0,
            est_llm_cost_usd=round(tokens / 1e6 * 0.15, 4)))
    os.makedirs(reports_dir, exist_ok=True)
    out = os.path.join(reports_dir, "evaluation.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    log.info("evaluation complete -> %s", out)
    return res


def main():
    print(json.dumps(evaluate(), indent=2))
    print("\nwrote reports/evaluation.json")


if __name__ == "__main__":
    main()
