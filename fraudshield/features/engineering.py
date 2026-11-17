
"""Feature engineering for the Fraud Detection Agent (System A)."""
from __future__ import annotations
import numpy as np, pandas as pd

def engineer(df: pd.DataFrame) -> pd.DataFrame:
    """Add causal behavioral features; rolling features use prior events only."""
    df = df.sort_values("timestamp").reset_index(drop=True)
    ts = pd.to_datetime(df["timestamp"]).astype("int64") // 10**9
    df["_ts"] = ts
    for col in ["sender", "receiver"]:
        grp = df.groupby(col)
        df[f"{col}_prev_ts"] = grp["_ts"].shift(1)
        df[f"{col}_prev_amt"] = grp["amount"].shift(1)
        df[f"{col}_amt_mean"] = grp["amount"].transform(lambda s: s.expanding().mean()).shift(1)
        df[f"{col}_amt_std"] = (grp["amount"].transform(lambda s: s.expanding().std())
                                 .shift(1).fillna(1.0))
        # tx count in trailing 24h
        df[f"{col}_cnt_24h"] = _rolling_count(ts.values, df[col].values, 86400)
    df["sender_unique_receivers_24h"] = _rolling_unique_count(
        ts.values, df["sender"].values, df["receiver"].values, 86400)
    df["receiver_unique_senders_24h"] = _rolling_unique_count(
        ts.values, df["receiver"].values, df["sender"].values, 86400)
    df["amt_z_sender"] = ((df["amount"] - df["sender_amt_mean"])
                          / df["sender_amt_std"].replace(0, 1))
    df["amt_z_receiver"] = ((df["amount"] - df["receiver_amt_mean"])
                            / df["receiver_amt_std"].replace(0, 1))
    df["sec_since_sender_prev"] = (df["_ts"] - df["sender_prev_ts"]).fillna(1e9)
    df["amt_ratio_prev_in"] = np.where(
        df["receiver_prev_amt"].notna() & (df["receiver_prev_amt"] > 0),
        df["amount"] / df["receiver_prev_amt"], 0.0)
    df["near_10k"] = (df["amount"].between(9_000, 9_999)).astype(float)
    dates = pd.to_datetime(df["timestamp"])
    df["log_amount"] = np.log1p(df["amount"].clip(lower=0))
    df["hour"] = dates.dt.hour
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["day_of_week"] = dates.dt.day_of_week
    df["is_weekend"] = (dates.dt.day_of_week >= 5).astype(float)
    return df


def _rolling_count(ts, keys, window):
    """Per-key count of events within trailing `window` seconds (sorted ts)."""
    out = np.zeros(len(ts), dtype=int)
    from collections import defaultdict, deque
    dq: dict = defaultdict(deque)
    for i, (t, k) in enumerate(zip(ts, keys)):
        q = dq[k]
        while q and t - q[0] > window: q.popleft()
        out[i] = len(q); q.append(t)
    return out


def _rolling_unique_count(ts, keys, values, window):
    """Per-key distinct event values in the prior `window` seconds."""
    from collections import Counter, defaultdict, deque

    events: dict = defaultdict(deque)
    counts: dict = defaultdict(Counter)
    out = np.zeros(len(ts), dtype=int)
    for i, (timestamp, key, value) in enumerate(zip(ts, keys, values)):
        queue = events[key]
        counter = counts[key]
        while queue and timestamp - queue[0][0] > window:
            _, expired_value = queue.popleft()
            counter[expired_value] -= 1
            if counter[expired_value] == 0:
                del counter[expired_value]
        out[i] = len(counter)
        queue.append((timestamp, value))
        counter[value] += 1
    return out


FEATURES = ["amount", "amt_z_sender", "amt_z_receiver", "sec_since_sender_prev",
            "amt_ratio_prev_in", "near_10k", "sender_cnt_24h",
            "receiver_cnt_24h", "hour", "log_amount", "hour_sin", "hour_cos",
            "day_of_week", "is_weekend", "sender_unique_receivers_24h",
            "receiver_unique_senders_24h"]
