"""External synthetic schemas plus M6-compatible canonical sample regression."""
import io, zipfile
import pandas as pd
from fraudshield.dashboard.dataset_adapters import identify, standardise, read_sample_upload


def test_paysim_hour_not_minute():
    d=pd.DataFrame({'step':[1,1,2],'type':['PAYMENT']*3,'amount':[10,25,80],
                    'nameOrig':['A','A','B'],'nameDest':['B','C','C'],'isFraud':[0,1,0]})
    o,m=standardise(d)
    assert m['dataset']=='PaySim' and not m['temporal_patterns_supported']
    assert o.timestamp.iloc[0]==o.timestamp.iloc[1]
    assert o.label.tolist()==[0,1,0]


def test_samld_date_clock():
    d=pd.DataFrame({'Time':['10:35:19'],'Date':['2022-10-07'],'Sender_account':[111],
                    'Receiver_account':[222],'Amount':[15], 'Is_laundering':[1]})
    o,m=standardise(d)
    assert m['dataset']=='SAML-D' and m['temporal_patterns_supported']
    assert o.timestamp.dt.second.iloc[0]==19


def test_ibm_bank_account_disambiguation_and_self_transfer():
    d=pd.DataFrame({'Timestamp':['2022/09/01 00:20']*2,'From Bank':[10,11],
                    'Account':['X','X'],'To Bank':[10,12],'Account.1':['X','Y'],
                    'Amount Paid':[30,100],'Is Laundering':[0,1]})
    o,m=standardise(d)
    assert m['excluded_self_transfers']==1
    assert len(o)==1 and o.sender.iloc[0]=='11:X' and o.receiver.iloc[0]=='12:Y'


def test_amlsim_integer_tick_not_real_minutes():
    d=pd.DataFrame({'TX_ID':[10,11], 'SENDER_ACCOUNT_ID':[2,4],
                    'RECEIVER_ACCOUNT_ID':[3,5], 'TX_AMOUNT':[3,7],
                    'TIMESTAMP':[0,1], 'IS_FRAUD':[False,True]})
    o,m=standardise(d)
    assert not m['temporal_patterns_supported'] and o.label.tolist()==[0,1]


def test_canonical_m6_case():
    from fraudshield.fraud_ml.scenario_catalog import generate_case
    d=generate_case('RAPID-CHAIN')
    o,m=standardise(d)
    assert m['dataset']=='FraudShield / canonical' and m['temporal_patterns_supported']
    assert len(o)==len(d)


def test_zip_priority_and_bounded_rows():
    with io.BytesIO() as buf:
        with zipfile.ZipFile(buf,'w') as z:
            z.writestr('accounts.csv','ACCOUNT_ID\n1\n')
            z.writestr('transactions.csv','TX_ID,SENDER_ACCOUNT_ID,RECEIVER_ACCOUNT_ID,TX_AMOUNT,TIMESTAMP,IS_FRAUD\n1,11,12,10,0,0\n2,11,13,20,1,1\n')
        data=buf.getvalue()
    d,m=read_sample_upload('bundle.zip',data,limit_rows=1)
    assert len(d)==1 and m['partial'] and m['source_member']=='transactions.csv'
