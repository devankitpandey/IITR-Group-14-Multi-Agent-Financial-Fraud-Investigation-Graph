"""End-to-end investigation on the real processed AMLworld sample (notebook 02 output).

Skipped automatically when datasets/processed/amlworld/ has not been built on this machine.
"""
import pandas as pd
import pytest

from fraudshield.core.config import Settings
from fraudshield.data.sources import ProcessedParquetSource
from fraudshield.services.health import health_check
from fraudshield.services.investigation import InvestigationService, load_data

SETTINGS = Settings(data_source="processed")
pytestmark = pytest.mark.skipif(
    not ProcessedParquetSource(SETTINGS.processed_dir, SETTINGS.processed_dataset).available(),
    reason="processed dataset not built (run notebooks 00 → 02)")


@pytest.fixture(scope="module")
def processed():
    return load_data(settings=SETTINGS)


def test_processed_case_runs_end_to_end(processed):
    service = InvestigationService(SETTINGS).fit(processed)
    hold = processed[processed["split"] == "holdout"]
    hold = hold.assign(_ts=pd.to_datetime(hold.timestamp).astype("int64") // 10**9)
    scored = service.supervisor.detector.score(hold)
    row = scored.sort_values("score", ascending=False).iloc[0]

    ctx, _ = service.case_context(scored, hold, row["tx_id"])
    case, md, _ = service.investigate("FRD-P", ctx, hold, label=row["scenario"])

    assert case.status == "closed"
    assert case.flags and all(f.tx_id.startswith(("aml_", "inj_")) for f in case.flags)
    # Bug B2: real IDs must count as transaction references
    assert not any("no transaction reference" in i.detail for i in case.critic_issues)
    assert "human investigation" in md.lower()


def test_health_reports_processed_source():
    status = health_check(SETTINGS)
    assert status["settings"]["data_source"] == "processed"
    assert status["deployment"]["dataset_available"] is True
