
"""Investigation service: single orchestration path for CLI and UI.

Wraps dataset loading, detector fitting, case context extraction and the
supervisor workflow so entry points never duplicate wiring.
"""
from __future__ import annotations
import os
import time
import numpy as np
import pandas as pd

from ..core.config import Settings, get_settings
from ..core.logging import get_logger
from ..core.state import CaseState
from ..data.sources import get_source
from ..agents.orchestration import get_supervisor

log = get_logger("services.investigation")


def load_data(data_dir: str | None = None, settings: Settings | None = None) -> pd.DataFrame:
    """Load the internal transaction frame from the configured source.

    ``FRAUDSHIELD_DATA_SOURCE=synthetic`` (default) reads/generates ``data/transactions.csv``;
    ``processed`` reads notebook 02's train/val/test Parquet files. ``data_dir`` only
    overrides the synthetic CSV folder. See ``fraudshield.data.sources`` for the columns.
    """
    source = get_source(settings, data_dir=data_dir)
    df = source.load()
    log.info("loaded %d transactions from %s source", len(df), source.name)
    return df


REQUIRED_TX_COLS = ("sender", "receiver", "amount", "timestamp")


def load_uploaded(transactions_file, accounts_file=None) -> tuple[pd.DataFrame, list[str]]:
    """Load user-uploaded CSVs into the same schema as the bundled dataset.

    Accepts the **canonical notebook-00 schema** (the seeded demo format:
    ``tx_id, ts, src_acct, dst_acct, amount_base[, is_suspicious, typology]``)
    or the legacy app schema (``sender, receiver, amount, timestamp``).
    Returns (df, notes); df has the columns tx_id, sender, receiver, amount,
    timestamp, scenario, split, with scenario="unlabeled" and split="holdout"
    when the upload omits labels.
    """
    notes: list[str] = []
    raw = pd.read_csv(transactions_file)
    if {"ts", "src_acct", "dst_acct", "amount_base"} <= set(raw.columns):
        notes.append("canonical schema detected (notebook-00 / seeded demo format)")
        df = pd.DataFrame({
            "tx_id": raw["tx_id"].astype(str) if "tx_id" in raw.columns
                     else [f"UP{i:05d}" for i in range(1, len(raw) + 1)],
            "sender": raw["src_acct"].astype(str),
            "receiver": raw["dst_acct"].astype(str),
            "amount": raw["amount_base"].astype(float),
            "timestamp": pd.to_datetime(raw["ts"], utc=True).dt.tz_convert(None),
        })
        if "is_suspicious" in raw.columns:
            suspicious = raw["is_suspicious"].astype(bool)
            df["scenario"] = np.where(
                suspicious, raw.get("typology", pd.Series(index=raw.index, dtype=object))
                .fillna("laundering"), "normal")
            df["split"] = "holdout"
        else:
            df["scenario"] = "unlabeled"
            df["split"] = "holdout"
            notes.append("no labels — all rows treated as “unlabeled”")
    else:
        missing = [c for c in REQUIRED_TX_COLS if c not in raw.columns]
        if missing:
            raise ValueError(f"transactions CSV is missing required column(s): "
                             f"{', '.join(missing)} (expected canonical ts/src_acct/"
                             f"dst_acct/amount_base or legacy sender/receiver/amount/timestamp)")
        df = raw
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        if "tx_id" not in df.columns:
            df.insert(0, "tx_id", [f"UP{i:05d}" for i in range(1, len(df) + 1)])
            notes.append("no tx_id column — ids generated (UP00001…)")
        for col, default in (("scenario", "unlabeled"), ("split", "holdout")):
            if col not in df.columns:
                df[col] = default
                notes.append(f"no {col} column — all rows treated as “{default}”")
    df = df.sort_values("timestamp").reset_index(drop=True)

    if accounts_file is not None:
        accounts = pd.read_csv(accounts_file)
        if "account_id" not in accounts.columns:
            notes.append("accounts CSV has no account_id column — ignored")
        else:
            known = set(accounts["account_id"].astype(str))
            seen = set(df["sender"].astype(str)) | set(df["receiver"].astype(str))
            unknown = sorted(seen - known)
            notes.append(f"{len(seen)} account(s) in transactions; "
                         f"{len(seen & known)} listed in accounts CSV")
            if unknown:
                notes.append(f"{len(unknown)} account(s) absent from accounts CSV, "
                             f"e.g. {', '.join(unknown[:5])}")
    log.info("uploaded dataset loaded: %d tx, notes=%s", len(df), notes)
    return df, notes


class InvestigationService:
    """Facade over the supervisor + detector used by all entry points."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.supervisor = get_supervisor(self.settings)

    def fit(self, df: pd.DataFrame) -> "InvestigationService":
        """Fit the detection model on the dev split."""
        self.supervisor.fit_detector(df[df["split"] == "dev"])
        return self

    def case_context(self, scored: pd.DataFrame, hold: pd.DataFrame,
                     tx_id: str) -> tuple[pd.DataFrame, pd.Series]:
        """Context window: flagged tx sharing involved accounts within 72h."""
        if "_ts" not in hold.columns:
            hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
        row = scored[scored["tx_id"] == tx_id].iloc[0]
        accts = {row["sender"], row["receiver"]}
        ctx = hold[((hold["sender"].isin(accts)) | (hold["receiver"].isin(accts))) &
                   ((hold["_ts"] - row["_ts"]).abs() <= self.settings.case_window_hours * 3600)]
        ctx = pd.concat([ctx, scored.loc[[row.name]]]).drop_duplicates("tx_id")
        return ctx, row

    def investigate(self, case_id: str, ctx: pd.DataFrame,
                    hold: pd.DataFrame, label=None) -> tuple[CaseState, str, float]:
        """Run the full agent workflow; returns (case, report_md, elapsed_s)."""
        t0 = time.time()
        case = self.supervisor.open_case(case_id, ctx, label=label)
        case = self.supervisor.investigate(case, ctx, hold)
        md = self.supervisor.report(case)
        return case, md, time.time() - t0

    def investigate_by_tx(self, scored: pd.DataFrame, hold: pd.DataFrame,
                          tx_id: str) -> tuple[CaseState, str, float]:
        """Convenience: build context from a transaction id and investigate."""
        ctx, row = self.case_context(scored, hold, tx_id)
        return self.investigate(f"FRD-{tx_id}", ctx, hold, label=row["scenario"])

    def save_report(self, case_id: str, md: str) -> str:
        """Write a report to the reports dir; returns the file path."""
        os.makedirs(self.settings.reports_dir, exist_ok=True)
        out = os.path.join(self.settings.reports_dir, f"{case_id}.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write(md)
        log.info("report %s written -> %s", case_id, out)
        return out


def investigate_case(sup, scored, hold, tx_id):
    """Backward-compatible helper (previously defined in fraudshield/app.py)."""
    service = InvestigationService(sup.s)
    service.supervisor = sup
    return service.investigate_by_tx(scored, hold, tx_id)
