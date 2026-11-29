import pandas as pd
from fraudshield.dashboard.dataset_adapters import standardise
from fraudshield.dashboard.preprocessing_audit import audit

def test_audit_counts_and_string_labels():
    frame = pd.DataFrame({'step':[1,1,2,3], 'nameOrig':['A','A','B','C'], 'nameDest':['B','B','C','D'], 'amount':[10,10,float('inf'),20], 'isFraud':['0','0','1','1']})
    norm, meta = standardise(frame)
    report = audit(frame,norm,meta,{'source_member':'sample.csv','partial':False},'hash')
    assert report['accepted_rows']==3
    assert report['invalid_rows']==1
    assert report['duplicate_raw_rows_after_first']==1
    assert norm.label.tolist()==[0,0,1]
