"""Backward-compatible dataset interface used by the integrated workflow."""
from .data_generator import generate_transactions,split_scenarios

def generate(n=10000,accounts=500,seed=42):
    return generate_transactions(n_background=n,n_accounts=accounts,seed=seed)

def split_by_scenario(df,seed=42):
    parts=split_scenarios(df,seed=seed)
    return parts['train'],parts['test']
