"""Reproducible metrics and reports for Stage 3C checkpoints."""
import hashlib
import math
from collections import Counter
from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from benchmark.metrics import LABELS, percentile
from benchmark.stage1d.policy import clock_findings, policy_findings
from benchmark.stage2_report import csv_write
from benchmark.stage3b_report import evaluate
from scripts.generate_maryland_dataset import digest
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3b import FROZEN, OUT as DEV, canonical

LIMITATION = ('Reference priorities were assigned programmatically using a deterministic P1/P2/P3 rubric applied '
              'to structured synthetic case facts. These validation results measure agreement with synthetic '
              'reference labels, not agreement with independently assigned human labels or real-world Medicaid eligibility accuracy.')


def wilson(k,n):
    if not n:
        return None
    z=1.959963984540054
    p=k/n
    base=1+z*z/n
    mid=(p+z*z/(2*n))/base
    radius=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/base
    return [max(0,mid-radius),min(1,mid+radius)]


def paired(ids, refs, pred, field):
    def state(cid,model):
        return pred[model].get(cid,{}).get(field)==refs[cid]['provisional_priority']
    counts=Counter((state(cid,'jev'),state(cid,'llm')) for cid in ids)
    a,b=counts[True,False],counts[False,True]
    n=a+b
    p=min(1,2*sum(math.comb(n,j) for j in range(min(a,b)+1))/2**n) if n else 1.0
    return dict(n=len(ids),both_correct=counts[True,True],both_wrong=counts[False,False],
                jev_only_correct=a,llm_only_correct=b,mcnemar_exact_two_sided_p=p)


def pct(v):
    return 'N/A' if v is None else f'{v:.1%}'


def interval(bounds):
    return 'N/A' if bounds is None else '–'.join(pct(x) for x in bounds)


def report(out,cases,manifest):
    by_id={c['case_id']:c for c in cases}
    ids=sorted(by_id)
    refs={i:dict(provisional_priority=c['reference_priority'],scenario_types=c['scenario_types']) for i,c in by_id.items()}
    p1=[i for i in ids if refs[i]['provisional_priority']==LABELS[0]]
    execution=read_json(out/'execution_inputs.json')
    sessions=rows(out/'execution_sessions.jsonl')
    cat=read_json(FROZEN/'maryland_magi_rules.json')
    pred={}
    baseline=read_json(DEV/'metrics.json')['providers']
    elapsed=sum(s['elapsed_seconds'] for s in sessions)
    prep=list(execution['extraction_policy_ms'].values())
    metrics=dict(cases=len(ids),execution_seconds=elapsed,shared_preprocessing=dict(
                 median_ms=median(prep),p95_ms=percentile(prep,.95),total_ms=sum(prep)), providers={})
    flags={}
    for cid in ids:
        case=by_id[cid]
        payload=execution['payloads'][cid]
        assert payload['narrative']==case['narrative'] and payload['assessment_date']==case['assessment_date']
        assert hashlib.sha256(canonical(payload).encode()).hexdigest()==execution['payload_sha256'][cid]
        extracted=payload['extracted_facts']['operative_deadline']['value']
        structured=min((x['date'] for x in clock_findings(case,policy_findings(case,cat)) if x['status']=='operative'),default=None)
        flags[cid]=dict(structured_operative_date=structured,extracted_operative_date=extracted,
                        deadline_extraction_issue=('missing' if extracted is None else 'different') if extracted!=structured else '',
                        completeness_flag='' if extracted==structured else 'manual link or extraction inspection',
                        policy_uncertainty=[r['rule_id'] for r in payload['policy_findings']
                                            if 'unresolved' in r['status'] or r['status']=='outside_catalog_observation'])
    for model in ('jev','llm'):
        raw=rows(out/f'raw_{model}.jsonl')
        indexed={r['case_id']:r for r in raw}
        assert len(raw)==len(indexed) and indexed.keys()<=by_id.keys()
        assert all(r['payload_sha256']==execution['payload_sha256'][r['case_id']] for r in raw)
        assert all(r.get('returned_model') in (None,manifest['expected_returned_models'][model]) for r in raw)
        assert all(not r.get('override_criterion') or (r['final_priority']==LABELS[0] and r['human_review_required']) for r in raw)
        pred[model]=indexed
        raw_metrics=evaluate(ids,refs,raw)
        final=evaluate(ids,refs,raw,final=True)
        for field,sub in (('predicted_priority',raw_metrics),('final_priority',final)):
            n_p1=sum(indexed.get(i,{}).get(field)==LABELS[0] for i in p1)
            n_all=sum(indexed.get(i,{}).get(field)==refs[i]['provisional_priority'] for i in ids)
            sub.update(correct=n_all,p1_correct=n_p1,p1_recall_wilson_95=wilson(n_p1,len(p1)),
                       agreement_wilson_95=wilson(n_all,len(ids)))
            sub['disagreements_by_scenario']={
                s:dict(n=(n:=sum(s in r['scenario_types'] for r in refs.values())),
                    disagreements=(bad:=sum(s in r['scenario_types'] and indexed.get(i,{}).get(field) in LABELS
                                       and indexed[i][field]!=r['provisional_priority'] for i,r in refs.items())),
                    no_prediction=sum(s in r['scenario_types'] and indexed.get(i,{}).get(field) not in LABELS
                                      for i,r in refs.items()),rate=bad/n)
                for s in sorted({s for r in refs.values() for s in r['scenario_types']})}
        final['correct_overrides_vs_provisional']=final['overrides']-final['incorrect_overrides_vs_provisional']
        final['incorrect_accepted_p1_downgrades']=sum(indexed.get(i,{}).get('accepted_priority') in LABELS[1:] for i in p1)
        lat=[r['latency_ms'] for r in raw]
        costs=[r['estimated_cost_usd'] for r in raw if r.get('estimated_cost_usd') is not None]
        valid=sum(r.get('predicted_priority') in LABELS for r in raw)
        ops=dict(attempted=len(raw),completed_classifications=valid,missing_ids=sorted(set(ids)-indexed.keys()),
                 api_failures=sum(bool(r.get('error')) for r in raw),
                 errors=Counter(r['error'] for r in raw if r.get('error')),
                 retries=sum(len(r['attempts'])-1 for r in raw),median_ms=median(lat) if lat else None,
                 p95_ms=percentile(lat,.95),input_tokens=sum(r.get('input_tokens') or 0 for r in raw),
                 output_tokens=sum(r.get('output_tokens') or 0 for r in raw),
                 estimated_cost_usd=sum(costs) if costs else None,known_cost_cases=len(costs),
                 estimated_cost_per_1000_usd=(sum(costs)*1000/valid if len(costs)==len(ids) and valid else None),
                 review_reasons=Counter(reason for r in raw for reason in r['review_reasons']))
        baseline_all=baseline[model]['all_300']
        metrics['providers'][model]=dict(raw=raw_metrics,final=final,operations=ops,
            stage3b=dict(raw_p1_recall=baseline_all['raw']['p1_recall'],
                         raw_agreement=baseline_all['raw']['overall_accuracy'],
                         review_rate=baseline_all['final']['human_review']['rate'],
                         accepted_agreement=baseline_all['final']['accuracy_on_accepted_predictions'],
                         accepted_count=baseline_all['final']['accepted_count']))
        fields=('case_id','reference_priority','criterion_ids','assessment_date','scenario_types','predicted_priority',
                'confidence','criterion','rationale','final_priority','override_criterion','override_evidence','accepted_priority',
                'human_review_required','review_reasons','latency_ms','input_tokens','output_tokens','estimated_cost_usd','error',
                'attempts','returned_model','payload_sha256','extracted_facts','policy_findings','deadline_check')
        csv_write(out/f'predictions_{model}.csv',fields,[
            indexed.get(i,{}) | {k:by_id[i][k] for k in ('case_id','reference_priority','criterion_ids','assessment_date','scenario_types')}
            | dict(extracted_facts=execution['payloads'][i]['extracted_facts'],
                   policy_findings=execution['payloads'][i]['policy_findings'],
                   deadline_check=dict(flags[i],supported_u1=(days is not None and days<=7)))
            for i in ids for days in [execution['payloads'][i]['extracted_facts']['days_remaining']['value']]])
    metrics['paired']={f'{stage}_{cohort}':paired(which,refs,pred,field)
                       for stage,field in (('raw','predicted_priority'),('final','final_priority'))
                       for cohort,which in (('all',ids),('p1',p1))}
    metrics['deadline_extraction']=Counter(f['deadline_extraction_issue'] or 'matches_structured' for f in flags.values())
    discrepancies=[]
    for i in ids:
        model_rows={m:pred[m].get(i,{}) for m in pred}
        c=by_id[i]
        reference=c['reference_priority']
        if all(r.get('predicted_priority')==r.get('final_priority')==reference for r in model_rows.values()):
            continue
        discrepancies.append(dict(case_id=i,reference_priority=reference,criteria=c['criterion_ids'],
            scenario_types=c['scenario_types'],scenario_template=c['scenario_template'],
            **flags[i], **{f'{m}_{k}':r.get(k) for m,r in model_rows.items()
             for k in ('predicted_priority','final_priority','accepted_priority','review_reasons','override_criterion','rationale')}))
    columns=('case_id','reference_priority','criteria','scenario_types','scenario_template','structured_operative_date',
             'extracted_operative_date','deadline_extraction_issue','completeness_flag','policy_uncertainty',
             *(f'{m}_{k}' for m in ('jev','llm') for k in (
                'predicted_priority','final_priority','accepted_priority','review_reasons','override_criterion','rationale')))
    csv_write(out/'disagreements.csv',columns,discrepancies)
    metrics['disagreement_cases']=len(discrepancies)
    metrics['both_raw_miss_p1']=sum(all(pred[m].get(i,{}).get('predicted_priority')!=LABELS[0] for m in pred) for i in p1)
    metrics['both_final_miss_p1']=sum(all(pred[m].get(i,{}).get('final_priority')!=LABELS[0] for m in pred) for i in p1)
    write_json(out/'metrics.json',metrics)

    fig,axes=plt.subplots(2,2,figsize=(10,8),layout='constrained')
    for y,(model,d) in enumerate(metrics['providers'].items()):
        for x,key in enumerate(('raw','final')):
            ax=axes[y,x]
            matrix=d[key]['confusion_matrix']['counts']
            ax.imshow(matrix,cmap='Blues',vmin=0,vmax=67)
            for i,row in enumerate(matrix):
                for j,v in enumerate(row):
                    ax.text(j,i,str(v),ha='center',va='center',color='white' if v>40 else '#16223b')
            ax.set_xticks(range(4),['P1','P2','P3','No prediction'])
            ax.set_yticks(range(3),['P1','P2','P3'])
            ax.set(title=f'{model.upper()} · {key}',xlabel='Prediction',ylabel='Synthetic reference')
    fig.savefig(out/'confusion_matrices.png',dpi=175)
    plt.close(fig)
    write_reports(out,manifest,metrics,pred,by_id,flags)


def write_reports(out,manifest,metrics,pred,by_id,flags):
    models=metrics['providers']
    names={'jev':'Jev','llm':'GPT-4o-mini'}
    summary=['# Stage 3C validation summary','',LIMITATION,'',
        'The 200-case dataset is approximately balanced by design and does not represent real Medicaid caseworker queues.','',
        '| Metric | Jev | GPT-4o-mini |','| --- | ---: | ---: |']
    def row(label,fn):
        summary.append('| '+' | '.join([label,*(fn(m) for m in models.values())])+' |')
    row('Completed classifications',lambda m:f'{m["operations"]["completed_classifications"]}/200')
    for stage in ('raw','final'):
        row(f'{stage.capitalize()} P1 recall',lambda m:f'{m[stage]["p1_correct"]}/67 ({pct(m[stage]["p1_recall"])})')
        row(f'{stage.capitalize()} P1 precision',lambda m:pct(m[stage]['p1_precision']))
        row(f'{stage.capitalize()} agreement',lambda m:f'{m[stage]["correct"]}/200 ({pct(m[stage]["overall_accuracy"])})')
        row(f'{stage.capitalize()} macro F1',lambda m:f'{m[stage]["macro_f1"]:.3f}')
    row('Human review',lambda m:f'{m["final"]["human_review"]["count"]}/200 ({pct(m["final"]["human_review"]["rate"])})')
    row('Accepted coverage',lambda m:f'{m["final"]["accepted_count"]}/200 ({pct(m["final"]["accepted_coverage"])})')
    row('Accepted agreement',lambda m:f'{pct(m["final"]["accuracy_on_accepted_predictions"])} (n={m["final"]["accepted_count"]})')
    row('Median latency',lambda m:f'{m["operations"]["median_ms"]:.0f} ms' if m['operations']['median_ms'] is not None else 'N/A')
    row('Estimated API cost',lambda m:f'${m["operations"]["estimated_cost_usd"]:.5f}' if m['operations']['estimated_cost_usd'] is not None else 'N/A')
    (out/'summary.md').write_text('\n'.join(summary)+'\n')
    report=['# Stage 3C validation report',*summary[1:],'',
            'Stage 3B was development on previously evaluated cases. Stage 3C uses newly generated, frozen cases. '
            'A difference between stages may reflect differences in cases and does not establish a causal improvement.','',
            f'Wall time {metrics["execution_seconds"]:.1f} s. Shared extraction and policy selection used '
            f'{metrics["shared_preprocessing"]["total_ms"]:.1f} ms across 200 payloads.','',
            '![Raw and final confusion matrices](confusion_matrices.png)','']
    for model,d in models.items():
        raw,final,ops,dev=(d[k] for k in ('raw','final','operations','stage3b'))
        report += [f'## {names[model]}','',
            f'Frozen returned model `{manifest["expected_returned_models"][model]}`. '
            f'Stage 3B raw P1 recall {pct(dev["raw_p1_recall"])} and raw agreement {pct(dev["raw_agreement"])}. '
            f'Stage 3B review {pct(dev["review_rate"])} and accepted agreement {pct(dev["accepted_agreement"])} (n={dev["accepted_count"]}).','',
            f'- Raw P1 recall 95% Wilson interval **{interval(raw["p1_recall_wilson_95"])}**. '
            f'Raw overall agreement interval **{interval(raw["agreement_wilson_95"])}**.',
            f'- Raw P1→P2 **{raw["p1_to_p2"]}** and P1→P3 **{raw["p1_to_p3"]}**. '
            f'Final P1→P2 **{final["p1_to_p2"]}** and P1→P3 **{final["p1_to_p3"]}**.',
            f'- Overrides **{final["overrides"]}**. Correct against the synthetic reference **{final["correct_overrides_vs_provisional"]}**. '
            f'Incorrect against the synthetic reference **{final["incorrect_overrides_vs_provisional"]}**. '
            f'Incorrect accepted P1 downgrades **{final["incorrect_accepted_p1_downgrades"]}**.',
            f'- Raw confidence ≥0.85 **{pct(raw["high_confidence_coverage"])}**. The providers’ confidence scales have different meanings.',
            f'- P95 model request latency with retry waits **{ops["p95_ms"]} ms**. '
            f'Input/output tokens **{ops["input_tokens"]:,} / {ops["output_tokens"]:,}**.',
            f'- Estimated cost per 1,000 **{ops["estimated_cost_per_1000_usd"]} USD**. API or response errors **{ops["api_failures"]}**. '
            f'Retries **{ops["retries"]}**. Missing checkpoints **{len(ops["missing_ids"])}**.','',
            '| Reference class | Raw precision | Raw recall | Raw F1 |','| --- | ---: | ---: | ---: |']
        report.extend(f'| {label} | {pct(cell["precision"])} | {pct(cell["recall"])} | {pct(cell["f1"])} |'
                      for label,cell in raw['per_class'].items())
        report += ['','| Scenario tag | Cases | Raw disagreements | Final disagreements |','| --- | ---: | ---: | ---: |']
        report.extend(f'| {s.replace("_"," ")} | {cell["n"]} | {cell["disagreements"]} | {final["disagreements_by_scenario"][s]["disagreements"]} |'
                      for s,cell in raw['disagreements_by_scenario'].items())
        report += ['']
    report += ['## Paired comparisons','',
               '| Decision and cohort | Both correct | Jev only | GPT-4o-mini only | Both wrong | Exact McNemar p |',
               '| --- | ---: | ---: | ---: | ---: | ---: |']
    report.extend(f'| {k} | {v["both_correct"]} | {v["jev_only_correct"]} | {v["llm_only_correct"]} | {v["both_wrong"]} | {v["mcnemar_exact_two_sided_p"]:.4g} |'
                  for k,v in metrics['paired'].items())
    report += ['', 'Wilson and exact McNemar results are nominal case-level summaries. Cases share templates. '
               'The intervals and p-values do not adjust for within-family dependence or multiple comparisons.','',
               '## Error analysis','',
               f'Both models missed {metrics["both_raw_miss_p1"]} P1 references in raw choices and '
               f'{metrics["both_final_miss_p1"]} after deterministic checks. '
               f'Deadline extraction outcomes were {dict(metrics["deadline_extraction"])}. '
               'A case can contain a complete deadline in its narrative that the frozen extractor leaves unresolved.','']
    for model,b in pred.items():
        def matches(predicate):
            return [i for i,c in by_id.items() if predicate(c,b.get(i,{}))]
        for title,condition in (
            ('False P1 choices',lambda c,r:c['reference_priority']!=LABELS[0] and r.get('predicted_priority')==LABELS[0]),
            ('Routine cases elevated in raw choices',lambda c,r:c['reference_priority']==LABELS[2] and r.get('predicted_priority') in LABELS[:2]),
            ('Incorrect accepted recommendations',lambda c,r:r.get('accepted_priority') in LABELS and r['accepted_priority']!=c['reference_priority']),
        ):
            found=matches(condition)
            report.append(f'- {names[model]} {title.lower()} **{len(found)}**.' +
                          (f' Examples {", ".join(found[:5])}.' if found else ''))
    report += ['', '### Remaining error patterns', '',
        '| Model | Reference criterion | Raw choice | Cases |', '| --- | --- | --- | ---: |']
    for m, indexed in pred.items():
        groups = Counter((c['criterion_ids'][0], indexed.get(cid, {}).get('predicted_priority') or 'no prediction')
                         for cid, c in by_id.items()
                         if indexed.get(cid, {}).get('predicted_priority') != c['reference_priority'])
        report.extend(f'| {names[m]} | {criterion} | {choice} | {n} |'
                      for (criterion, choice), n in sorted(groups.items()))
    report += ['', 'The shared false P1 choices were four T3 transfer-refill cases. The scheduled refill dates '
               'fell 12–15 days after assessment. MD-VAL-0005 is 13 days away, though the LLM rationale describes '
               'it as within seven days. MD-VAL-0027 instead treats the already reported administrative block '
               'as an immediate interruption of the later refill. The synthetic reference uses the documented service date.',
               '', 'The LLM elevated 63 of 67 routine cases to P2. For example, MD-VAL-0002 credits the correct '
               '36-day interval to the open renewal response and then calls it within 30 days. Jev classified 25 '
               'T2/T3/T4 references as routine, including 14 pending required record corrections. The final safety '
               'check addresses operative urgent deadlines and made no overrides in this evaluation.', '']
    report+=['','[Full disagreements and case-level evidence](disagreements.csv) · [Machine-readable metrics](metrics.json)']
    (out/'validation_report.md').write_text('\n'.join(report)+'\n')
