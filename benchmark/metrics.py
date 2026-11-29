"""Explicit-denominator agreement metrics for provisional synthetic references."""
import math
from collections import Counter
from statistics import median
from app.services.priority_classifier import LABELS


def ratio(n,d):return n/d if d else None


def percentile(values,q):
    if not values:return None
    xs=sorted(values);pos=(len(xs)-1)*q;lo=int(pos);hi=math.ceil(pos)
    return xs[lo]+(xs[hi]-xs[lo])*(pos-lo)


def measure(ids,refs,predictions,rates):
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate evaluation IDs')
    by_id={p['case_id']:p for p in predictions}
    if len(by_id)!=len(predictions) or not set(by_id)<=set(ids):raise ValueError('Duplicate or foreign prediction IDs')
    matrix=[[0]*4 for _ in LABELS];accepted=[];latencies=[];known_costs=[]
    review=abstain=high=errors=missing=0;attempted=0
    for cid in ids:
        ref=refs[cid]['provisional_priority'];r=by_id.get(cid)
        pred=r.get('predicted_priority') if r and r.get('status')!='error' else None
        if pred not in LABELS:pred=None
        matrix[LABELS.index(ref)][LABELS.index(pred) if pred else 3]+=1
        if r is None:missing+=1;review+=1;abstain+=1;continue
        attempted+=1;errors+=r.get('status')=='error'
        flag=bool(r.get('human_review_required',True));ab=bool(r.get('abstained',True))
        review+=flag;abstain+=ab
        conf=r.get('confidence');threshold=r.get('confidence_threshold')
        if conf is not None and threshold is not None and math.isfinite(conf) and conf>=threshold and pred:high+=1
        if r.get('accepted_priority'):
            if flag or ab or r['accepted_priority']!=pred:raise ValueError('Accepted route bypasses review/abstention')
            accepted.append(r['accepted_priority']==ref)
        latency=r.get('latency_ms')
        if latency is not None and math.isfinite(latency) and latency>=0:latencies.append(latency)
        it,ot=r.get('input_tokens'),r.get('output_tokens')
        if it is not None and ot is not None and rates is not None:
            known_costs.append((it*rates['input_usd_per_million']+ot*rates['output_usd_per_million'])/1e6)
    classes={}
    for k,label in enumerate(LABELS):
        tp=matrix[k][k];fp=sum(matrix[j][k] for j in range(3) if j!=k);fn=sum(matrix[k])-tp
        precision=tp/(tp+fp) if tp+fp else 0.;recall=tp/(tp+fn) if tp+fn else 0.
        classes[label]=dict(precision=precision,recall=recall,f1=2*precision*recall/(precision+recall) if precision+recall else 0.,support=sum(matrix[k]))
    n=len(ids);p1=sum(matrix[0]);wrong3=matrix[0][2];wrong2=matrix[0][1]
    return dict(reference_count=n,attempted=attempted,api_error_count=errors,missing_prediction_count=missing,
        overall_accuracy=ratio(sum(matrix[i][i] for i in range(3)),n),
        macro_f1=sum(c['f1'] for c in classes.values())/3,per_class=classes,
        confusion_matrix={'rows_reference':list(LABELS),'columns_predicted':list(LABELS)+['NO_PREDICTION'],'counts':matrix},
        urgent_case_analysis={'p1_reference_count':p1,'p1_as_p3_count':wrong3,'p1_as_p3_percentage_of_p1':100*wrong3/p1 if p1 else None,
            'p1_as_p2_count':wrong2,'p1_as_p2_percentage_of_p1':100*wrong2/p1 if p1 else None,
            'p1_no_prediction_count':matrix[0][3],
            'accepted_p1_as_p3_count':sum(refs[i]['provisional_priority']=='P1_URGENT' and r.get('accepted_priority')=='P3_ROUTINE' for i,r in by_id.items())},
        human_review={'count':review,'rate':ratio(review,n)},abstention={'count':abstain,'rate':ratio(abstain,n)},
        high_confidence_coverage=ratio(high,n),accepted_coverage=ratio(len(accepted),n),
        accepted_count=len(accepted),accuracy_on_accepted_predictions=ratio(sum(accepted),len(accepted)),
        latency={'median_ms':median(latencies) if latencies else None,'p95_ms':percentile(latencies,.95),'observations':len(latencies),'includes_failed_attempts':True},
        cost={'estimated_cost_per_1000_attempted_cases_usd':sum(known_costs)/attempted*1000 if attempted and len(known_costs)==attempted else None,
            'known_usage_count':len(known_costs),'estimated_total_known_usage_usd':sum(known_costs) if known_costs else None,
            'api_billed_cost_usd':None,'rates':rates},
        denominator_policy='Overall accuracy/recall and coverage use all selected IDs, including errors/missing rows. Raw choices count even if abstained. Zero-division class precision/F1=0; empty accepted accuracy=null. Cost/latency use attempted records; unknown cost remains null.')
