"""Feature contract shared by training and inference; never use scenario labels."""
import numpy as np
import pandas as pd

FEATURE_COLUMNS = ['log_amount','sender_prior_count','receiver_prior_count','hour_sin','hour_cos']


def build_features(df):
    required={'tx_id','sender','receiver','amount','timestamp'}
    missing=required-set(df.columns)
    if missing: raise ValueError(f'Missing transaction fields: {sorted(missing)}')
    if df.tx_id.duplicated().any(): raise ValueError('Duplicate transaction IDs')
    d=df.copy()
    d['timestamp']=pd.to_datetime(d.timestamp,errors='raise')
    d['amount']=pd.to_numeric(d.amount,errors='raise')
    if d.timestamp.isna().any() or d.amount.isna().any() or (d.amount<=0).any():
        raise ValueError('Missing timestamps or nonpositive amounts')
    # Stable chronological order; counts exclude the current transaction and future rows.
    d=d.sort_values(['timestamp','tx_id'])
    d['log_amount']=np.log1p(d.amount)
    d['sender_prior_count']=d.groupby('sender').cumcount()
    d['receiver_prior_count']=d.groupby('receiver').cumcount()
    hour=d.timestamp.dt.hour+d.timestamp.dt.minute/60
    d['hour_sin']=np.sin(2*np.pi*hour/24)
    d['hour_cos']=np.cos(2*np.pi*hour/24)
    return d[FEATURE_COLUMNS].sort_index()
