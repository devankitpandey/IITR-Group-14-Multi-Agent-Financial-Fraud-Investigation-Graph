
"""Account-level graph features for the Graph Intelligence Agent.

Computed from canonical transactions (notebook 00 output: tx_id, ts, src_acct,
dst_acct, amount_base, is_suspicious). All aggregates are plain pandas groupbys
so they scale to millions of edges; no per-edge NetworkX loops.

Leakage rules (ProjectFlow.md §2):
- `community_risk` (fraction of counterparties known suspicious) is built from
  TRAIN-period labels only and must never see validation/test labels.
- `typology`, `scenario_id` and `is_suspicious` are never emitted as features.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Per-account features produced by account_graph_features().
ACCOUNT_FEATURES = [
    "n_sent", "n_received", "amt_sent_log", "amt_received_log",
    "unique_dst", "unique_src", "fan_out_ratio", "fan_in_ratio",
    "passthrough_ratio", "tx_per_active_day", "sent_received_amt_ratio",
    "degree", "community_risk_src", "community_risk_dst",
    # multi-hop structure
    "reciprocal_ratio", "nbr_passthrough_max", "nbr_fanout_max",
    "nbr_fanin_max", "community_risk_2hop", "community_risk_amt",
]

# Per-transaction feature vector used by the model: graph context of both
# endpoints plus rolling-window velocity features and simple descriptors.
TX_FEATURES = (
    [f"src_{c}" for c in ACCOUNT_FEATURES if not c.startswith("community")]
    + [f"dst_{c}" for c in ACCOUNT_FEATURES if not c.startswith("community")]
    + ["community_risk_src", "community_risk_dst",
       "community_risk_2hop_src", "community_risk_2hop_dst",
       "community_risk_amt_src", "community_risk_amt_dst",
       "is_reciprocal",
       "amount_log", "hour", "is_weekend",
       "src_cnt_24h", "dst_cnt_24h",
       "src_unique_dst_24h", "dst_unique_src_24h",
       "sec_since_src_prev", "amt_z_src", "amt_z_dst", "amt_ratio_prev_in"]
)

_EPS = 1e-9


def account_graph_features(tx: pd.DataFrame,
                           train_suspicious_accounts: set[str] | None = None
                           ) -> pd.DataFrame:
    """Aggregate the transaction graph into one feature row per account.

    tx: canonical transactions with columns ts, src_acct, dst_acct, amount_base.
    train_suspicious_accounts: accounts labelled suspicious in the TRAIN period
        only; used for the community-risk (labelled-neighbour) features.
    """
    sent = tx.groupby("src_acct").agg(
        n_sent=("tx_id", "size"),
        amt_sent=("amount_base", "sum"),
        unique_dst=("dst_acct", "nunique"),
    )
    received = tx.groupby("dst_acct").agg(
        n_received=("tx_id", "size"),
        amt_received=("amount_base", "sum"),
        unique_src=("src_acct", "nunique"),
    )
    feats = sent.join(received, how="outer").fillna(0.0)
    feats.index.name = "acct"

    first_seen = pd.concat([tx[["src_acct", "ts"]].rename(columns={"src_acct": "acct"}),
                            tx[["dst_acct", "ts"]].rename(columns={"dst_acct": "acct"})]
                           ).groupby("acct")["ts"].agg(["min", "max"])
    active_days = (first_seen["max"] - first_seen["min"]).dt.total_seconds() / 86400.0
    feats["tx_per_active_day"] = ((feats["n_sent"] + feats["n_received"])
                                  / (active_days.reindex(feats.index).fillna(0) + 1.0))

    feats["amt_sent_log"] = np.log1p(feats["amt_sent"].clip(lower=0))
    feats["amt_received_log"] = np.log1p(feats["amt_received"].clip(lower=0))
    # fan-out: one sender spreading to many distinct receivers (layering)
    feats["fan_out_ratio"] = feats["unique_dst"] / (feats["n_sent"] + _EPS)
    # fan-in: many distinct senders converging on one receiver (collection / mule)
    feats["fan_in_ratio"] = feats["unique_src"] / (feats["n_received"] + _EPS)
    # pass-through: nearly everything received is sent back out
    feats["passthrough_ratio"] = (np.minimum(feats["amt_sent"], feats["amt_received"])
                                  / (np.maximum(feats["amt_sent"], feats["amt_received"]) + _EPS))
    feats["sent_received_amt_ratio"] = feats["amt_sent"] / (feats["amt_received"] + 1.0)
    feats["degree"] = feats["unique_src"] + feats["unique_dst"]

    # community risk: share of counterparties already known suspicious (train labels only)
    labelled = set(train_suspicious_accounts or ())
    if labelled:
        bad_dst = tx["dst_acct"].isin(labelled).groupby(tx["src_acct"]).mean()
        bad_src = tx["src_acct"].isin(labelled).groupby(tx["dst_acct"]).mean()
        feats["community_risk_src"] = bad_dst.reindex(feats.index).fillna(0.0)
        feats["community_risk_dst"] = bad_src.reindex(feats.index).fillna(0.0)
    else:
        feats["community_risk_src"] = 0.0
        feats["community_risk_dst"] = 0.0

    _add_multihop_features(tx, feats, labelled)
    return feats


def _add_multihop_features(tx: pd.DataFrame, feats: pd.DataFrame,
                           labelled: set[str]) -> None:
    """2-node cycles, 2-hop label propagation and neighbour-structure stats.

    All pandas merges over the edge list (O(E log E)); labels come from the
    train period only. Mutates `feats` in place.
    """
    pairs = tx[["src_acct", "dst_acct"]].drop_duplicates()

    # reciprocal edges: A->B and B->A both exist (2-node cycle / circular flow)
    rev = pairs.rename(columns={"src_acct": "dst_acct", "dst_acct": "src_acct"})
    recip = pairs.merge(rev, on=["src_acct", "dst_acct"], how="inner")
    recip_counts = pd.concat([
        recip.groupby("src_acct").size(),
        recip.groupby("dst_acct").size(),
    ], axis=1).sum(axis=1)
    feats["reciprocal_ratio"] = (recip_counts.reindex(feats.index).fillna(0.0)
                                 / (feats["degree"] + _EPS)).clip(0, 1)

    # neighbour structure: max pass-through / fan-out / fan-in among counterparties
    nbr_stats = feats[["passthrough_ratio", "fan_out_ratio", "fan_in_ratio",
                       "community_risk_src"]]
    nbr = pairs.merge(nbr_stats, left_on="dst_acct", right_index=True, how="left")
    agg = nbr.groupby("src_acct").agg(
        nbr_passthrough_max=("passthrough_ratio", "max"),
        nbr_fanout_max=("fan_out_ratio", "max"),
        # 2-hop label propagation: mean community risk of my receivers
        community_risk_2hop=("community_risk_src", "mean"),
    )
    nbr_in = pairs.merge(feats[["fan_in_ratio"]], left_on="src_acct",
                         right_index=True, how="left")
    agg["nbr_fanin_max"] = nbr_in.groupby("dst_acct")["fan_in_ratio"].max()
    for col in ("nbr_passthrough_max", "nbr_fanout_max", "nbr_fanin_max",
                "community_risk_2hop"):
        feats[col] = agg[col].reindex(feats.index).fillna(0.0)

    # amount-weighted community risk: share of rupees sent to suspicious accounts
    if labelled:
        bad_amt = (tx["amount_base"] * tx["dst_acct"].isin(labelled)).groupby(
            tx["src_acct"]).sum()
        tot_amt = tx["amount_base"].groupby(tx["src_acct"]).sum()
        feats["community_risk_amt"] = (bad_amt / (tot_amt + _EPS)).reindex(
            feats.index).fillna(0.0)
    else:
        feats["community_risk_amt"] = 0.0


def reciprocal_edge_mask(tx: pd.DataFrame) -> pd.Series:
    """Boolean Series (aligned to tx index): True when the reverse edge exists."""
    pairs = tx[["src_acct", "dst_acct"]].drop_duplicates()
    rev = pairs.rename(columns={"src_acct": "dst_acct", "dst_acct": "src_acct"})
    recip = pairs.merge(rev, on=["src_acct", "dst_acct"], how="inner")
    keys = set(zip(recip["src_acct"], recip["dst_acct"]))
    return pd.Series(list(zip(tx["src_acct"], tx["dst_acct"])), index=tx.index).isin(keys)


def attach_graph_features(tx: pd.DataFrame, acct_feats: pd.DataFrame) -> pd.DataFrame:
    """Return a per-transaction model matrix: endpoint graph features, rolling
    24h velocity features (prior events only), plus simple descriptors."""
    order = np.argsort(pd.to_datetime(tx["ts"]).values, kind="stable")
    df = tx.iloc[order].reset_index(drop=True).copy()
    per_tx = [c for c in ACCOUNT_FEATURES if not c.startswith("community")]
    src = acct_feats[per_tx].add_prefix("src_")
    dst = acct_feats[per_tx].add_prefix("dst_")
    df = df.join(src, on="src_acct").join(dst, on="dst_acct")
    df["community_risk_src"] = df["src_acct"].map(acct_feats["community_risk_src"]).fillna(0.0)
    df["community_risk_dst"] = df["dst_acct"].map(acct_feats["community_risk_dst"]).fillna(0.0)
    df["community_risk_2hop_src"] = df["src_acct"].map(acct_feats["community_risk_2hop"]).fillna(0.0)
    df["community_risk_2hop_dst"] = df["dst_acct"].map(acct_feats["community_risk_2hop"]).fillna(0.0)
    df["community_risk_amt_src"] = df["src_acct"].map(acct_feats["community_risk_amt"]).fillna(0.0)
    df["community_risk_amt_dst"] = df["dst_acct"].map(acct_feats["community_risk_amt"]).fillna(0.0)
    df["is_reciprocal"] = reciprocal_edge_mask(df).astype(float)
    ts = pd.to_datetime(df["ts"])
    df["amount_log"] = np.log1p(df["amount_base"].clip(lower=0))
    df["hour"] = ts.dt.hour
    df["is_weekend"] = (ts.dt.day_of_week >= 5).astype(float)
    _add_rolling_features(df, ts)
    return df[TX_FEATURES].fillna(0.0)


def _add_rolling_features(df: pd.DataFrame, ts: pd.Series) -> None:
    """Trailing-24h velocity and pass-through features; prior events only.

    Vectorized: cumsum-based expanding stats and groupby shifts (no per-group
    Python lambdas), so it scales to multi-million-row frames.
    """
    from .engineering import _rolling_count, _rolling_unique_count
    secs = (ts.astype("int64") // 10**9).to_numpy()
    src, dst = df["src_acct"].to_numpy(), df["dst_acct"].to_numpy()
    df["src_cnt_24h"] = _rolling_count(secs, src, 86400)
    df["dst_cnt_24h"] = _rolling_count(secs, dst, 86400)
    df["src_unique_dst_24h"] = _rolling_unique_count(secs, src, dst, 86400)
    df["dst_unique_src_24h"] = _rolling_unique_count(secs, dst, src, 86400)

    amt = df["amount_base"].astype(float)
    for prefix, key in (("src", "src_acct"), ("dst", "dst_acct")):
        keyed = amt.groupby(df[key], sort=False)
        n_prev = keyed.cumcount()                      # events before this one
        sum_prev = keyed.cumsum() - amt
        sq_prev = (amt * amt).groupby(df[key], sort=False).cumsum() - amt * amt
        mean_prev = sum_prev / n_prev.where(n_prev > 0)
        var_prev = (sq_prev / n_prev.where(n_prev > 0) - mean_prev ** 2).clip(lower=0)
        std_prev = np.sqrt(var_prev).fillna(1.0).replace(0, 1)
        df[f"amt_z_{prefix}"] = ((amt - mean_prev) / std_prev).fillna(0.0)
    prev_in_amt = amt.groupby(df["dst_acct"], sort=False).shift(1)
    df["amt_ratio_prev_in"] = np.where(prev_in_amt.notna() & (prev_in_amt > 0),
                                       amt / prev_in_amt, 0.0)
    prev_src_ts = pd.Series(secs, index=df.index).groupby(df["src_acct"],
                                                          sort=False).shift(1)
    df["sec_since_src_prev"] = (pd.Series(secs, index=df.index) - prev_src_ts).fillna(1e9)
