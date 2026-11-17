"""Learning tests with known expected transaction patterns."""
from pathlib import Path
import pandas as pd
from fraudshield.graph_intelligence.graph import investigate

DATA = Path(__file__).resolve().parents[1] / "test_data" / "fraud_scenarios_labeled.csv"

def test_known_scenarios():
    df = pd.read_csv(DATA)
    assert len(df) == 19
    assert df.tx_id.is_unique
    assert (df.label == "rapid_pass_through").sum() == 4
    assert (df.label == "circular_flow").sum() == 3
    assert (df.label == "unusual_spike").sum() == 4
    assert (df.label == "normal").sum() == 8

def test_cycle_found():
    df = pd.read_csv(DATA)
    result = investigate(df, ["TX201", "TX202", "TX203"])
    assert any(set(c) == {"E100", "F200", "G300"} for c in result["cycles"])

def test_chain_edges_found():
    df = pd.read_csv(DATA)
    result = investigate(df, ["TX101", "TX102", "TX103", "TX104"])
    ids = {e["tx_id"] for e in result["edges"]}
    assert {"TX101", "TX102", "TX103", "TX104"} <= ids
