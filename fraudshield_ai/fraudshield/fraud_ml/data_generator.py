"""Reproducible synthetic data for academic fraud investigations; no real customers."""
from pathlib import Path
from datetime import timedelta
import numpy as np
import pandas as pd

COLUMNS = ['tx_id','sender','receiver','amount','timestamp','label','scenario_id']
SUSPICIOUS = {'rapid_pass_through','circular_flow','unusual_spike'}


def generate_transactions(n_background=10000, n_accounts=500, seed=42):
    if n_background < 1 or n_accounts < 80:
        raise ValueError('Use at least 1 background transaction and 80 accounts')
    rng = np.random.default_rng(seed)
    accounts = [f'A{i:04d}' for i in range(n_accounts)]
    start = pd.Timestamp('2026-01-01')
    rows = []
    for i in range(n_background):
        a = int(rng.integers(n_accounts)); b = int(rng.integers(n_accounts - 1))
        if b >= a: b += 1
        rows.append((f'TX{i:07d}',accounts[a],accounts[b],round(float(rng.lognormal(5.0,0.95)),2),
                     start + timedelta(minutes=int(rng.integers(0, 60*24*60))), 'normal',f'N-{i:07d}'))
    # Distinct account groups make the graph cases interpretable. Accounts remain within 500.
    # 4 scenarios of each type, 4 transfers each; 16 cases, 64 injected transfers.
    for j in range(16):
        label = ['rapid_pass_through','circular_flow','unusual_spike','legitimate_lookalike'][j%4]
        nodes = accounts[j*5:j*5+5]
        t0 = start + timedelta(days=5+j*3, hours=8)
        if label == 'circular_flow':
            edges = [(nodes[0],nodes[1]),(nodes[1],nodes[2]),(nodes[2],nodes[3]),(nodes[3],nodes[0])]
        elif label == 'unusual_spike':
            edges = [(nodes[0],nodes[k]) for k in range(1,5)]
        else:
            edges = [(nodes[k],nodes[k+1]) for k in range(4)]
        for k,(sender,receiver) in enumerate(edges):
            # Legitimate lookalikes have large payments but widely spaced timestamps.
            delta = 1440*k if label == 'legitimate_lookalike' else 4*k
            amount = 9800 - 250*k if label != 'unusual_spike' else 12500 + 2000*k
            rows.append((f'INJ{j:03d}{k}',sender,receiver,float(amount),
                         t0+timedelta(minutes=delta),label,f'SCENARIO-{j:03d}'))
    df = pd.DataFrame(rows,columns=COLUMNS)
    return df.sort_values(['timestamp','tx_id']).reset_index(drop=True)


def split_scenarios(df, seed=42, train_fraction=.6, validation_fraction=.2):
    """Scenario-group-disjoint partitions; labels are never passed to model features."""
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1-train_fraction:
        raise ValueError('Invalid split fractions')
    rng = np.random.default_rng(seed)
    # Stratify groups by label, retaining each entire injected chain/cycle in one partition.
    group_labels = df.groupby('scenario_id',sort=False)['label'].first()
    assigned = {}
    for label, groups in group_labels.groupby(group_labels):
        ids = np.array(groups.index.tolist(),dtype=object)
        rng.shuffle(ids)
        n = len(ids)
        cut1 = int(n*train_fraction); cut2 = int(n*(train_fraction+validation_fraction))
        for key, values in [('train',ids[:cut1]),('validation',ids[cut1:cut2]),('test',ids[cut2:])]:
            assigned.update({v:key for v in values})
    splits = {key:df.loc[df.scenario_id.map(assigned).eq(key)].copy().reset_index(drop=True)
              for key in ('train','validation','test')}
    return splits


def write_datasets(output_dir, n_background=10000, n_accounts=500, seed=42):
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    df=generate_transactions(n_background,n_accounts,seed)
    df.to_csv(out/'all_labeled.csv',index=False)
    for name, part in split_scenarios(df,seed).items():
        part.to_csv(out/f'{name}.csv',index=False)
    return df
