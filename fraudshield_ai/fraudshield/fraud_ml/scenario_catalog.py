"""Synthetic, reproducible scenario suite for integration and UI demonstrations.

Scenario labels are ground truth for TESTING ONLY; never pass them to ML/RAG.
Each case is independent so a UI can display clean, interpretable graphs.
"""
from __future__ import annotations
from datetime import datetime, timedelta
from pathlib import Path
import json
import pandas as pd

COLUMNS = ['tx_id', 'sender', 'receiver', 'amount', 'timestamp', 'label', 'scenario_id']

# Positive = deliberately suspicious synthetic behavior, not proof of actual fraud.
CATALOG = [
    ('RAPID-CHAIN', 'rapid_pass_through', True, 'Four hops in twelve minutes'),
    ('CIRCULAR-FAST', 'circular_flow', True, 'Four transfers returning to origin'),
    ('FANOUT-SPIKE', 'unusual_spike', True, 'One account sends four unusually large payments'),
    ('FANIN-BURST', 'fan_in', True, 'Four accounts transfer to one recipient'),
    ('SPLIT-TRANSFER', 'split_transfer', True, 'Many smaller transfers in a short window'),
    ('REPEATED-PAIR', 'repeated_pair', True, 'Repeated rapid payments between two accounts'),
    ('CHAIN-LOW', 'low_value_chain', True, 'Rapid chain below the high-amount rule'),
    ('PAYROLL', 'legitimate_payroll', False, 'Routine employer payroll fan-out'),
    ('INVOICE', 'legitimate_invoice', False, 'Large ordinary invoice payment'),
    ('SAVINGS', 'legitimate_savings', False, 'Single savings account transfer'),
    ('SLOW-CHAIN', 'legitimate_slow_chain', False, 'Transfers separated by days'),
    ('REFUND', 'legitimate_refund', False, 'Reversal/refund between accounts'),
    ('ORDINARY', 'legitimate_ordinary', False, 'Small unrelated ordinary payments'),
    ('LARGE-LOOKALIKE', 'legitimate_large_lookalike', False, 'Large transfers with long gaps'),
]


def generate_case(case_id: str, base: datetime | None = None) -> pd.DataFrame:
    """Generate one case with stable IDs, amounts and timestamps."""
    known = {r[0]: r for r in CATALOG}
    if case_id not in known:
        raise ValueError(f'Unknown scenario: {case_id}')
    _, label, _, _ = known[case_id]
    base = base or datetime(2026, 3, 1, 9)
    a = [f'{case_id.replace("-", "")}-A{i}' for i in range(6)]
    edges = []  # (sender, receiver, amount, minutes_since_start)
    if case_id in ('RAPID-CHAIN', 'CHAIN-LOW', 'SLOW-CHAIN', 'LARGE-LOOKALIKE'):
        amounts = [9800, 9550, 9300, 9050]
        if case_id == 'CHAIN-LOW': amounts = [430, 420, 410, 400]
        gap = 4 if case_id in ('RAPID-CHAIN', 'CHAIN-LOW') else 1440
        edges = [(a[i], a[i+1], amounts[i], i*gap) for i in range(4)]
    elif case_id == 'CIRCULAR-FAST':
        edges = [(a[i], a[(i+1) % 4], 9600-100*i, 3*i) for i in range(4)]
    elif case_id in ('FANOUT-SPIKE', 'PAYROLL'):
        amounts = [12500+2000*i for i in range(4)] if case_id == 'FANOUT-SPIKE' else [3200, 3300, 3000, 3400]
        gap = 2 if case_id == 'FANOUT-SPIKE' else 5
        edges = [(a[0], a[i+1], amounts[i], i*gap) for i in range(4)]
    elif case_id == 'FANIN-BURST':
        edges = [(a[i+1], a[0], 7800-100*i, i*2) for i in range(4)]
    elif case_id == 'SPLIT-TRANSFER':
        edges = [(a[0], a[1], 1900+10*i, i*3) for i in range(6)]
    elif case_id == 'REPEATED-PAIR':
        edges = [(a[i%2], a[(i+1)%2], 2100+50*i, i*3) for i in range(6)]
    elif case_id == 'INVOICE':
        edges = [(a[0], a[1], 22000, 0)]
    elif case_id == 'SAVINGS':
        edges = [(a[0], a[1], 6500, 0)]
    elif case_id == 'REFUND':
        edges = [(a[0], a[1], 1500, 0), (a[1], a[0], 1500, 1440)]
    elif case_id == 'ORDINARY':
        edges = [(a[0], a[1], 80, 0), (a[2], a[3], 150, 250), (a[4], a[5], 65, 600)]
    rows = [(f'{case_id}-TX{i+1:03d}', u, v, float(amt),
             (base + timedelta(minutes=minutes)).isoformat(), label, case_id)
            for i, (u,v,amt,minutes) in enumerate(edges)]
    return pd.DataFrame(rows, columns=COLUMNS)


def generate_catalog() -> pd.DataFrame:
    """Return all cases in one dataframe with unique account/transaction IDs."""
    return pd.concat([generate_case(row[0]) for row in CATALOG], ignore_index=True)


def export_catalog(folder: str | Path) -> dict:
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for cid, label, positive, description in CATALOG:
        case = generate_case(cid)
        case.to_csv(out / f'{cid}.csv', index=False)
        manifest.append({'case_id':cid, 'pattern':label, 'expected_suspicious':positive,
                         'description':description, 'transactions':len(case),
                         'csv':f'{cid}.csv'})
    generate_catalog().to_csv(out / 'all_scenarios.csv', index=False)
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return {'directory':str(out), 'case_count':len(manifest), 'manifest':manifest}
