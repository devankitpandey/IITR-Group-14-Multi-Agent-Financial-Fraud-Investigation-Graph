"""Auditable adapters for external *synthetic* transaction research datasets.

Dataset-specific timestamps preserve simulation resolution.  Uploaded label columns
are retained only for post-prediction evaluation, never training features.
Data limits are explicit: a bounded preview is not claimed as a full-file scan.
"""
from __future__ import annotations

import io
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd

ROW_LIMIT = 25_000
MAX_UPLOAD_BYTES = 160 * 1024 * 1024


def _name(col):
    return str(col).lower().strip().replace(' ', '_').replace('-', '_').replace('.', '_')


def identify(columns: list[str] | pd.Index) -> str:
    c = {_name(x) for x in columns}
    if {'step', 'nameorig', 'namedest', 'amount'} <= c: return 'PaySim'
    if {'sender_account', 'receiver_account', 'is_laundering'} <= c: return 'SAML-D'
    if {'from_bank', 'to_bank', 'amount_paid', 'is_laundering'} <= c: return 'IBM AMLworld'
    if {'sender_account_id', 'receiver_account_id', 'tx_amount', 'timestamp'} <= c: return 'AMLSim'
    if {'sender', 'receiver', 'amount', 'timestamp'} <= c: return 'FraudShield / canonical'
    return 'Custom / unrecognized'


def _resolve(columns, *aliases):
    names = {_name(x): x for x in columns}
    for a in aliases:
        if _name(a) in names: return names[_name(a)]
    return None


def standardise(frame: pd.DataFrame, kind: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Return canonical fields and provenance, without inferring nonexistent accounts.

    The native data may contain additional columns and is never overwritten.
    """
    if frame.empty: raise ValueError('No transaction rows to analyse.')
    kind = kind or identify(frame.columns)
    df = frame.copy()
    cols = list(df.columns)
    meta = {'dataset': kind, 'time_resolution': 'native', 'temporal_patterns_supported': True,
            'notes': [], 'is_synthetic': True}
    if kind == 'PaySim':
        tx = pd.Series([f'PAYSIM-{i}' for i in range(len(df))], index=df.index)
        sender = df[_resolve(cols,'nameOrig')].astype('string')
        receiver = df[_resolve(cols,'nameDest')].astype('string')
        amount = df[_resolve(cols,'amount')]
        step = pd.to_numeric(df[_resolve(cols,'step')], errors='coerce')
        if step.isna().any() or (step < 0).any():raise ValueError('Invalid PaySim simulation step.')
        ts = pd.Timestamp('2022-01-01') + pd.to_timedelta(step, unit='h')
        label = df[_resolve(cols,'isFraud')]
        meta.update(time_resolution='hour', temporal_patterns_supported=False,
                    notes=['PaySim step means simulated hours, not transaction minutes.',
                           'Transaction IDs are assigned sequentially within this imported slice.'])
    elif kind == 'SAML-D':
        tx = pd.Series([f'SAMLD-{i}' for i in range(len(df))], index=df.index)
        sender = df[_resolve(cols,'Sender_account')].astype('string')
        receiver = df[_resolve(cols,'Receiver_account')].astype('string')
        amount = df[_resolve(cols,'Amount')]
        date = df[_resolve(cols,'Date')].astype('string')
        clock = df[_resolve(cols,'Time')].astype('string')
        ts = pd.to_datetime(date + ' ' + clock, errors='coerce')
        label = df[_resolve(cols,'Is_laundering')]
        meta.update(time_resolution='seconds',notes=['Synthetic laundering-type labels retained for evaluation only.'])
    elif kind == 'IBM AMLworld':
        tx = pd.Series([f'IBMW-{i}' for i in range(len(df))],index=df.index)
        orig = _resolve(cols,'Account')
        dest = _resolve(cols,'Account.1')
        if dest is None:
            raise ValueError('IBM AMLworld requires both Account and Account.1 columns. Do not collapse duplicate account headings.')
        sender = df[_resolve(cols,'From Bank')].astype('string') + ':' + df[orig].astype('string')
        receiver = df[_resolve(cols,'To Bank')].astype('string') + ':' + df[dest].astype('string')
        amount = df[_resolve(cols,'Amount Paid')]
        ts = pd.to_datetime(df[_resolve(cols,'Timestamp')],errors='coerce')
        label = df[_resolve(cols,'Is Laundering')]
        meta.update(time_resolution='minutes', notes=['Account IDs are qualified by bank ID to avoid cross-bank account collisions.',
                                                         'Amounts are in the Payment Currency; cross-currency sums need conversion.'])
    elif kind == 'AMLSim':
        tx = df[_resolve(cols,'TX_ID')].astype('string')
        sender = df[_resolve(cols,'SENDER_ACCOUNT_ID')].astype('string')
        receiver = df[_resolve(cols,'RECEIVER_ACCOUNT_ID')].astype('string')
        amount = df[_resolve(cols,'TX_AMOUNT')]
        ticks = pd.to_numeric(df[_resolve(cols,'TIMESTAMP')], errors='coerce')
        if ticks.isna().any() or (ticks<0).any():raise ValueError('Invalid AMLSim simulation tick.')
        # Synthetic representation for sorting only. The original tick scale is unknown.
        ts = pd.Timestamp('2022-01-01') + pd.to_timedelta(ticks, unit='D')
        label_col = _resolve(cols,'IS_FRAUD')
        label = df[label_col] if label_col else None
        meta.update(time_resolution='simulation tick (unknown unit)',temporal_patterns_supported=False,
                    notes=['AMLSim simulation ticks are NOT interpreted as real days or minutes. The placeholder date is only for stable sorting.',
                           'This import uses transaction rows; accounts/alerts are optional supporting tables not joined automatically.'])
    elif kind == 'FraudShield / canonical':
        tx = df[_resolve(cols,'tx_id','transaction_id')].astype('string')
        sender = df[_resolve(cols,'sender')].astype('string')
        receiver = df[_resolve(cols,'receiver')].astype('string')
        amount = df[_resolve(cols,'amount')]
        ts = pd.to_datetime(df[_resolve(cols,'timestamp')],errors='coerce')
        label_col = _resolve(cols,'label','is_fraud')
        label = df[label_col] if label_col else None
    else:
        raise ValueError('Unrecognized dataset. Use manual column mapping to analyse this file.')
    standard = pd.DataFrame({'tx_id':tx.astype('string').to_numpy(),
                             'sender':sender.astype('string').to_numpy(),
                             'receiver':receiver.astype('string').to_numpy(),
                             'amount':pd.to_numeric(amount,errors='coerce').to_numpy(),
                             'timestamp':pd.to_datetime(ts, errors='coerce').to_numpy()})
    if label is not None:
        lab = label.replace({'True':1,'False':0,'true':1,'false':0})
        lab = pd.to_numeric(lab,errors='coerce')
        if lab.notna().all() and lab.isin([0,1]).all(): standard['label'] = lab.astype(int).to_numpy()
        else:meta['notes'].append('Reference labels could not be converted to binary and were omitted.')
    reasons = [[] for _ in range(len(standard))]
    def flag(mask, reason):
        for i in np.flatnonzero(mask.fillna(False).to_numpy(dtype=bool)):
            reasons[i].append(reason)
    for col in ('tx_id','sender','receiver'):
        standard[col] = standard[col].str.strip()
        flag(standard[col].isna() | standard[col].eq(''), 'Missing or blank '+col)
    flag(standard.amount.isna(), 'Missing or non-numeric amount')
    flag(standard.amount.le(0), 'Non-positive amount')
    flag(standard.amount.notna() & ~np.isfinite(standard.amount), 'Non-finite amount')
    flag(standard.timestamp.isna(), 'Missing or invalid timestamp')
    invalid = pd.Series([bool(x) for x in reasons], index=standard.index)
    self_transfers = ~invalid & standard.sender.fillna('').eq(standard.receiver.fillna(''))
    flag(self_transfers, 'Self-transfer unsupported by graph engine')
    meta['dropped_invalid_rows'] = int(invalid.sum())
    meta['excluded_self_transfers'] = int(self_transfers.sum())
    meta['rejected_records'] = [{'source_row': i+1, 'reason': '; '.join(r)} for i,r in enumerate(reasons) if r]
    if self_transfers.any():
        meta['notes'].append('Self-transfers excluded from graph analysis: graph engine does not support them.')
    standard = standard.loc[~(invalid | self_transfers)].copy().reset_index(drop=True)
    if standard.empty:raise ValueError('No valid supported transactions remain after schema validation.')
    if standard.tx_id.duplicated().any():
        standard['tx_id'] = [f'{x}-{i}' for i,x in enumerate(standard.tx_id)]
        meta['notes'].append('Duplicate transaction IDs were made unique by adding a row suffix.')
    return standard,meta


def read_sample_upload(filename: str, data: bytes, *, limit_rows: int = ROW_LIMIT) -> tuple[pd.DataFrame,dict]:
    """Read a bounded import from CSV, XLSX, Parquet or a ZIP of those files.

    ZIP processing never extracts paths. Reads one transaction table only; large
    datasets are explicitly sampled as the first N rows, not full-dataset coverage.
    """
    if len(data)>MAX_UPLOAD_BYTES:raise ValueError('Uploaded archive exceeds 160 MB. Use a smaller subset.')
    name = filename.lower()
    info={'file':filename,'limit_rows':limit_rows, 'partial':False, 'source_member':filename}
    stream=io.BytesIO(data)
    if name.endswith('.zip'):
        with zipfile.ZipFile(stream) as z:
            candidates=[x for x in z.infolist() if not x.is_dir() and x.filename.lower().endswith(('.csv','.xlsx','.parquet'))]
            if not candidates:raise ValueError('The ZIP does not contain a supported CSV, XLSX or Parquet table.')
            def rank(x):
                s=x.filename.lower()
                if 'transactions.csv' in s or '_trans.csv' in s:return (0,s)
                if 'test-' in s and s.endswith('.parquet'):return (1,s)
                if 'sample' in s or 'transaction' in s:return (2,s)
                if 'account' in s or 'alert' in s:return (5,s)
                return (3,s)
            member=sorted(candidates,key=rank)[0]
            if member.file_size>1024*1024*1024:
                raise ValueError('Archive member exceeds 1 GB uncompressed. Partition before upload.')
            with z.open(member) as f:
                df=_read_table(member.filename,f,limit_rows)
            info['source_member']=member.filename
            info['source_size_bytes']=member.file_size
    else:
        df=_read_table(name,stream,limit_rows)
        info['source_size_bytes']=len(data)
    info['loaded_rows']=len(df)
    info['partial']=len(df)>=limit_rows
    info['dataset_detected']=identify(df.columns)
    return df, info


def _read_table(name, fileobj, limit):
    name=name.lower()
    if name.endswith('.csv'):
        return pd.read_csv(fileobj,nrows=limit,low_memory=False)
    if name.endswith('.xlsx'):
        # read_excel does not support a file-like stream with arbitrary ZIP member seek behavior
        return pd.read_excel(io.BytesIO(fileobj.read()),nrows=limit,engine='openpyxl')
    if name.endswith('.parquet'):
        try:import pyarrow.parquet as pq
        except ImportError as ex:
            raise ValueError('Parquet uploads need pyarrow. Install using: python -m pip install pyarrow') from ex
        # Parquet streaming row groups avoids reading entire datasets into pandas.
        buf=io.BytesIO(fileobj.read())
        p=pq.ParquetFile(buf)
        batches=[];remain=limit
        for batch in p.iter_batches(batch_size=min(5000,limit)):
            chunk=batch.to_pandas();batches.append(chunk.iloc[:remain]);remain-=len(chunk)
            if remain<=0:break
        return pd.concat(batches,ignore_index=True) if batches else pd.DataFrame(columns=p.schema.names)
    raise ValueError('Unsupported format: use CSV, XLSX, Parquet, or ZIP.')
