"""Owner: Sivaranjani — evidence quality, bounded review, safety and metrics."""
from sklearn.metrics import precision_recall_fscore_support,confusion_matrix
from fraudshield.rag_evidence.retriever import DOCS

def risk(signals,graph):
    score=min(100,round(45*max([s.score for s in signals],default=0)+15*bool(graph.get('paths'))+20*bool(graph.get('cycles'))+min(len(signals),5)*4))
    return {'score':score,'priority':'High' if score>=70 else 'Medium' if score>=40 else 'Low','indicators':(['flagged_transactions'] if signals else [])+(['linked_transfer_path'] if graph.get('paths') else [])+(['circular_flow'] if graph.get('cycles') else [])}

def critique(case):
    valid={d['source_id']:d for d in DOCS}
    issues=[]
    if not case.signals:issues.append('No flagged transaction identifiers')
    if not case.graph.get('edges'):issues.append('No transaction-linked graph evidence')
    if not case.evidence:issues.append('No retrieved guidance')
    for e in case.evidence:
        if e.source_id not in valid or e.excerpt!=valid[e.source_id]['text']:
            issues.append('Invalid or unsupported source excerpt: '+e.source_id)
    return {'approved':not issues,'issues':issues,'uncertainties':['Customer identity, economic purpose and legitimacy have not been established'],'human_review_required':True}

def detection_metrics(y_true,y_pred):
    p,r,f,_=precision_recall_fscore_support(y_true,y_pred,average='binary',zero_division=0)
    tn,fp,fn,tp=confusion_matrix(y_true,y_pred,labels=[0,1]).ravel()
    return {'precision':float(p),'recall':float(r),'f1':float(f),'false_positive_rate':float(fp/(fp+tn)) if fp+tn else 0.0,'tp':int(tp),'fp':int(fp),'fn':int(fn),'tn':int(tn)}
