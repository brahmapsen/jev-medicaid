"""Compute Stage 3D results from checkpointed provider responses."""
import hashlib
from collections import Counter, defaultdict
from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from benchmark.metrics import LABELS, percentile
from benchmark.stage2_report import csv_write
from benchmark.stage3b_report import evaluate
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3b import canonical
from scripts.run_stage3c import ROOT, require


def pct(v):
    return 'N/A' if v is None else f'{v:.1%}'


def report(out,cases,manifest):
    by_id={c['case_id']:c for c in cases}
    ids=sorted(by_id)
    refs={i:dict(provisional_priority=c['reference_priority']) for i,c in by_id.items()}
    inputs=read_json(out/'execution_inputs.json')
    payloads=inputs['payloads']
    hashes=inputs['payload_sha256']
    require(hashes.keys()==by_id.keys(),'Saved payload case join')
    for cid,p in payloads.items():
        require(hashlib.sha256(canonical(p).encode()).hexdigest()==hashes[cid]
                and p['narrative']==by_id[cid]['narrative'],'Saved payload mismatch')
    contrasts=defaultdict(list)
    extraction=defaultdict(Counter)
    for cid,c in by_id.items():
        if c['contrast_id']:
            contrasts[c['contrast_id']].append(cid)
        f=payloads[cid]['extracted_facts']
        e=extraction[c['style']]
        e['cases']+=1
        e['task_found']+=f['pending_task']['value'] is not None
        e['deadline_found']+=f['operative_deadline']['value'] is not None
        e['days_match_structured']+=f['days_remaining']['value']==c['days_remaining']
    previous=read_json(ROOT/'benchmark/stage3c/v1.0.0/metrics.json')['providers']
    metrics=dict(cases=len(cases),extraction_by_wording=extraction,shared_preprocessing_seconds=inputs['preprocessing_seconds'],
                 execution_seconds=sum(s['elapsed_seconds'] for s in rows(out/'execution_sessions.jsonl')),providers={})
    disagreements=[]
    for m in ('jev','llm'):
        raw=rows(out/f'raw_{m}.jsonl')
        idx={r['case_id']:r for r in raw}
        require(len(idx)==len(raw) and idx.keys()<=by_id.keys(),'Duplicate or unknown checkpoint')
        require(all(r['payload_sha256']==hashes[r['case_id']] and
                    r.get('returned_model') in (None,manifest['returned_models'][m]) for r in raw),'Response provenance')
        rstats=evaluate(ids,refs,raw)
        final=evaluate(ids,refs,raw,final=True)
        final['incorrect_accepted_recommendations']=sum(r.get('accepted_priority') is not None
              and r['accepted_priority']!=refs[r['case_id']]['provisional_priority'] for r in raw)
        final['incorrect_accepted_p1_downgrades']=sum(r.get('accepted_priority') in LABELS[1:] and
              refs[r['case_id']]['provisional_priority']==LABELS[0] for r in raw)
        latency=[r['latency_ms'] for r in raw]
        costs=[r['estimated_cost_usd'] for r in raw if r.get('estimated_cost_usd') is not None]
        ops=dict(completed=sum(r.get('predicted_priority') in LABELS for r in raw),errors=sum(bool(r.get('error')) for r in raw),
                 unattempted=sorted(set(ids)-idx.keys()), median_ms=median(latency) if latency else None,
                 p95_ms=percentile(latency,.95), estimated_cost_usd=sum(costs) if costs else None,
                 cost_records=len(costs),input_tokens=sum(r.get('input_tokens') or 0 for r in raw),
                 output_tokens=sum(r.get('output_tokens') or 0 for r in raw),retries=sum(len(r['attempts'])-1 for r in raw))
        flags=Counter()
        by_style=defaultdict(Counter)
        for i,c in by_id.items():
            row=idx.get(i,{})
            expected=c['reference_priority']
            choice=row.get('predicted_priority')
            flags.update(row.get('review_reasons',[]))
            by_style[c['style']]['cases']+=1
            by_style[c['style']]['raw_correct']+=choice==expected
            if choice!=expected or row.get('final_priority')!=expected:
                disagreements.append(dict(model=m,case_id=i,contrast_id=c['contrast_id'],family=c['family'],style=c['style'],
                    reference=expected,reference_criteria=c['criterion_ids'],raw=choice,final=row.get('final_priority'),
                    accepted=row.get('accepted_priority'),reference_days=c['days_remaining'],
                    extracted_days=payloads[i]['extracted_facts']['days_remaining']['value'],
                    review_reasons=row.get('review_reasons'),rationale=row.get('rationale'),narrative=c['narrative']))
        metrics['providers'][m]=dict(raw=rstats,final=final,operations=ops,review_reasons=flags,wording=by_style,
             matched_triplets_all_correct=sum(all(idx.get(i,{}).get('predicted_priority')==refs[i]['provisional_priority']
                                                for i in group) for group in contrasts.values()),
             stage3c=dict(p1_recall=previous[m]['raw']['p1_recall'],agreement=previous[m]['raw']['overall_accuracy'],
                          macro_f1=previous[m]['raw']['macro_f1'],review_rate=previous[m]['final']['human_review']['rate']))
        fields=('case_id','reference_priority','criterion_ids','family','contrast_id','style','assessment_date','narrative',
                'predicted_priority','criterion','rationale','confidence','final_priority','accepted_priority','human_review_required',
                'review_reasons','override_criterion','override_evidence','latency_ms','input_tokens','output_tokens','estimated_cost_usd',
                'attempts','error','returned_model','payload_sha256','extracted_facts','policy_findings')
        csv_write(out/f'predictions_{m}.csv',fields,
                  [by_id[i] | idx.get(i,{}) | {k:payloads[i][k] for k in ('extracted_facts','policy_findings')} for i in ids])
    csv_write(out/'disagreements.csv',('model','case_id','contrast_id','family','style','reference','reference_criteria',
                'raw','final','accepted','reference_days','extracted_days','review_reasons','rationale','narrative'),disagreements)
    write_json(out/'metrics.json',metrics)

    fig, axes=plt.subplots(2,2,figsize=(10,8),layout='constrained')
    for j,(m,entry) in enumerate(metrics['providers'].items()):
        for k,kind in enumerate(('raw','final')):
            counts=entry[kind]['confusion_matrix']['counts']
            ax=axes[j][k]
            ax.imshow(counts,cmap='Blues',vmin=0,vmax=67)
            for y,row in enumerate(counts):
                for x,n in enumerate(row):
                    ax.text(x,y,str(n),ha='center',va='center',color='white' if n>40 else '#18243a')
            ax.set_xticks(range(4),['P1','P2','P3','No prediction'])
            ax.set_yticks(range(3),['P1','P2','P3'])
            ax.set(title=f'{m.upper()} {kind}',xlabel='Predicted priority',ylabel='Synthetic reference')
    fig.savefig(out/'confusion_matrices.png',dpi=175)
    plt.close(fig)
    lines=['# Stage 3D logic-based validation results','',
           'Both models used the unchanged Stage 3B pipeline. Synthetic references were assigned from structured facts '
           'by Python under rubric v0.2.0. The cases are balanced by design and have no independent human validation. '
           'The experiment evaluates agreement with those synthetic references.','',
           '| Metric | Jev | GPT-4o-mini |','| --- | ---: | ---: |']
    def row(label,fn):
        lines.append('| '+' | '.join([label,*(fn(m) for m in metrics['providers'].values())])+' |')
    row('Completed',lambda m:f'{m["operations"]["completed"]}/200')
    row('Raw P1 recall',lambda m:f'{m["raw"]["confusion_matrix"]["counts"][0][0]}/67 ({pct(m["raw"]["p1_recall"])})')
    row('Raw P1 precision',lambda m:pct(m['raw']['p1_precision']))
    row('Raw agreement',lambda m:pct(m['raw']['overall_accuracy']))
    row('Raw macro F1',lambda m:f'{m["raw"]["macro_f1"]:.3f}')
    row('Final agreement',lambda m:pct(m['final']['overall_accuracy']))
    row('Final P1 recall',lambda m:pct(m['final']['p1_recall']))
    row('Overrides',lambda m:str(m['final']['overrides']))
    row('Human review',lambda m:f'{m["final"]["human_review"]["count"]}/200 ({pct(m["final"]["human_review"]["rate"])})')
    row('Accepted coverage',lambda m:f'{m["final"]["accepted_count"]}/200 ({pct(m["final"]["accepted_coverage"])})')
    row('Accepted agreement',lambda m:pct(m['final']['accuracy_on_accepted_predictions']))
    row('Incorrect accepted',lambda m:str(m['final']['incorrect_accepted_recommendations']))
    row('Median / p95 latency',lambda m:f'{m["operations"]["median_ms"]:.0f} / {m["operations"]["p95_ms"]:.0f} ms'
        if m['operations']['median_ms'] is not None else 'N/A')
    row('Estimated API cost',lambda m:f'${m["operations"]["estimated_cost_usd"]:.5f}' if m['operations']['estimated_cost_usd'] is not None else 'N/A')
    lines+=['',f'Wall time {metrics["execution_seconds"]:.1f} seconds. Shared preprocessing '
              f'{metrics["shared_preprocessing_seconds"]*1000:.1f} ms. Costs use the public rates inherited from Stage 3B and the recorded usage.','',
            '![Confusion matrices](confusion_matrices.png)','']
    for m,d in metrics['providers'].items():
        raw=d['raw']; final=d['final']; ops=d['operations']
        lines += [f'## {manifest["returned_models"][m]}','',
            f'Raw P1→P2 **{raw["p1_to_p2"]}** and P1→P3 **{raw["p1_to_p3"]}**. '
            f'Raw P2→P3 **{raw["confusion_matrix"]["counts"][1][2]}**. '
            f'Of {final["overrides"]} overrides, {final["incorrect_overrides_vs_provisional"]} disagreed with the synthetic reference. '
            f'All three cases were correctly classified in **{d["matched_triplets_all_correct"]}/{len(contrasts)}** contrast groups.',
            '',f'Errors **{ops["errors"]}**, retries **{ops["retries"]}**, unattempted **{len(ops["unattempted"])}**. '
               f'Input/output tokens **{ops["input_tokens"]:,} / {ops["output_tokens"]:,}**.','',
             '| Reference | Raw precision | Raw recall | Raw F1 |','| --- | ---: | ---: | ---: |']
        lines.extend(f'| {label} | {pct(v["precision"])} | {pct(v["recall"])} | {pct(v["f1"])} |'
                      for label,v in raw['per_class'].items())
        base=d['stage3c']
        lines+=['',f'Stage 3C raw P1 recall **{pct(base["p1_recall"])}**, overall agreement **{pct(base["agreement"])}**, '
                   f'macro F1 **{base["macro_f1"]:.3f}** and review **{pct(base["review_rate"])}**.','']
    lines+=['## Wording and extraction','',
            '| Wording | Cases | Tasks extracted | Dates extracted | Jev correct | LLM correct |',
            '| --- | ---: | ---: | ---: | ---: | ---: |']
    for style,c in sorted(extraction.items()):
        lines.append(f'| {style} | {c["cases"]} | {c["task_found"]} | {c["deadline_found"]} | '
                     f'{metrics["providers"]["jev"]["wording"][style]["raw_correct"]} | '
                     f'{metrics["providers"]["llm"]["wording"][style]["raw_correct"]} |')
    lines+=['','Wording was balanced within the matched priority groups. Families and case mixes can differ across wording buckets. '
              'This is an extraction sensitivity breakdown. Differences from Stage 3C reflect different cases under the same pipeline. '
              'Matched synthetic variants are dependent observations.','',
              '[Metrics](metrics.json) · [Disagreements](disagreements.csv) · [Dataset checks](dataset_quality_report.md)']
    (out/'validation_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
