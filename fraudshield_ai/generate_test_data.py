"""Generate the proposal-scale reproducible synthetic dataset."""
from pathlib import Path
from fraudshield.fraud_ml.data import generate, split_by_scenario

out = Path("test_data")
out.mkdir(exist_ok=True)
df = generate(n=10000, accounts=500, seed=42)
train, test = split_by_scenario(df, seed=42)
df.to_csv(out / "synthetic_10000.csv", index=False)
train.to_csv(out / "train.csv", index=False)
test.to_csv(out / "test.csv", index=False)
print(f"Saved {len(df)} rows; train={len(train)} test={len(test)}")
print(df.label.value_counts().to_string())
