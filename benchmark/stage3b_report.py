"""Local reporting for Stage 3B, with model choices separated from safety recommendations."""
import csv
import json
from collections import Counter
from statistics import median

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from benchmark.metrics import LABELS, measure, percentile
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3b import OUT, ROOT, canonical


def csv_write(path, records):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def evaluate(ids, refs, raw, *, final=False):
    projected = [dict(r, predicted_priority=r.get('final_priority') if final else r.get('predicted_priority'),
                      status='error' if r.get('error') else 'predicted',
                      abstained=bool(r.get('error') or r.get('priority_tie') or
                                     r.get('confidence') is None or r['confidence']<.85),
                      accepted_priority=r.get('accepted_priority') if final else None,
                      confidence_threshold=.85) for r in raw if r['case_id'] in ids]
    report = measure(ids, refs, projected, None)
    p1 = report['per_class']['P1_URGENT']
    report['p1_precision'] = p1['precision']
    report['p1_recall'] = p1['recall']
    report['p1_to_p2'] = report['confusion_matrix']['counts'][0][1]
    report['p1_to_p3'] = report['confusion_matrix']['counts'][0][2]
    if final:
        overridden = [r for r in projected if r.get('override_criterion')]
        report['overrides'] = len(overridden)
        report['incorrect_overrides_vs_provisional'] = sum(
            r['final_priority'] != refs[r['case_id']]['provisional_priority'] for r in overridden)
        report['override_case_ids'] = [r['case_id'] for r in overridden]
        report['high_confidence_accepted_coverage'] = sum(
            bool(r.get('accepted_priority')) and (r.get('confidence') or 0)>=.85 for r in projected)/len(ids)
    return report


def report(payloads, timings, refs, split):
    previous = ROOT/'benchmark/stage2/v1.0.0'
    flag_path = ROOT/'benchmark/stage3a/v1.0.0/reference_label_audit.csv'
    categories = {'policy_scope':'Policy applicability uncertainty','deadline_task_link':'Narrative ambiguity',
                  'processing_target_scope':'Missing information','resolved_vs_pending':'Potential reference-label inconsistency',
                  'independent_policy_review':'Policy applicability uncertainty'}
    review = []
    with flag_path.open(newline='',encoding='utf-8') as file:
        for row in csv.DictReader(file):
            review.append(row | dict(category=categories.get(row['issue'],'Other'),
                                     reviewer_disposition='', reviewer_notes=''))
    csv_write(OUT/'flagged_case_review.csv',review)
    flagged = {r['case_id'] for r in review}
    all_ids = sorted(refs)
    subsets = {'all_300':all_ids, 'unflagged_exploratory':[cid for cid in all_ids if cid not in flagged],
               'development':[cid for cid in all_ids if split[cid]=='development'],
               'internal_check':[cid for cid in all_ids if split[cid]=='internal_check']}
    csv_write(OUT/'fact_extraction_audit.csv',[
        dict(case_id=cid, partition=split[cid], assessment_date=p['assessment_date'],
             pending_task=p['extracted_facts']['pending_task']['value'],
             operative_deadline=p['extracted_facts']['operative_deadline']['value'],
             days_remaining=p['extracted_facts']['days_remaining']['value'],
             deadline_link_unresolved=p['extracted_facts']['deadline_link_unresolved'],
             facts_json=canonical(p['extracted_facts']), policy_json=canonical(p['policy_findings']),
             extraction_and_policy_ms=timings[cid]) for cid,p in sorted(payloads.items())])
    prep = list(timings.values())
    metrics = dict(subset_sizes={s:len(ids) for s,ids in subsets.items()}, flagged_cases=len(flagged),
                   case_review_rows=len(review), flagged_categories=Counter(r['category'] for r in review),
                   extraction_and_policy_overhead=dict(total_ms=sum(prep),median_ms=median(prep),p95_ms=percentile(prep,.95)),
                   total_execution_seconds=sum(r['elapsed_seconds'] for r in rows(OUT/'execution_sessions.jsonl')),
                   providers={})
    for m in ('jev','llm'):
        raw=rows(OUT/f'raw_{m}.jsonl')
        baseline=rows(previous/f'raw_{m}.jsonl')
        expected_hash = read_json(OUT/'frozen_manifest.json')['payload_sha256']
        assert len(raw)==len({r['case_id'] for r in raw})
        assert all(r['payload_sha256']==expected_hash[r['case_id']] for r in raw)
        compiled = {}
        for subset, ids in subsets.items():
            stage2 = measure(ids,refs,[r for r in baseline if r['case_id'] in ids],None)
            current_raw = evaluate(ids,refs,raw)
            current_final = evaluate(ids,refs,raw,final=True)
            compiled[subset] = dict(raw=current_raw, final=current_final,
                stage2=dict(p1_recall=stage2['per_class']['P1_URGENT']['recall'],
                            agreement=stage2['overall_accuracy'], review_rate=stage2['human_review']['rate']),
                delta_raw_p1_recall=current_raw['p1_recall']-stage2['per_class']['P1_URGENT']['recall'],
                delta_raw_agreement=current_raw['overall_accuracy']-stage2['overall_accuracy'],
                delta_final_review_rate=current_final['human_review']['rate']-stage2['human_review']['rate'])
        latency=[r['latency_ms'] for r in raw]
        baseline_latency=[r['latency_ms'] for r in baseline]
        stage2_cost=sum(r.get('estimated_cost_usd') or 0 for r in baseline)
        compiled['operational']=dict(attempted=len(raw), errors=sum(bool(r.get('error')) for r in raw),
            missing_ids=sorted(set(all_ids)-{r['case_id'] for r in raw}),
            median_ms=median(latency) if latency else None,p95_ms=percentile(latency,.95),
            input_tokens=sum(r.get('input_tokens') or 0 for r in raw),
            output_tokens=sum(r.get('output_tokens') or 0 for r in raw),
            estimated_cost_usd=sum(r.get('estimated_cost_usd') or 0 for r in raw),
            known_cost_cases=sum(r.get('estimated_cost_usd') is not None for r in raw),
            returned_models=sorted({r['returned_model'] for r in raw if r.get('returned_model')}),
            routing_reasons=Counter(reason for r in raw for reason in r['review_reasons']),
            model_review_reasons=Counter(r.get('model_review_reason','no_response') for r in raw),
            errors_by_type=Counter(r['error'] for r in raw if r.get('error')),
            stage2=dict(median_ms=median(baseline_latency), p95_ms=percentile(baseline_latency,.95),
                        estimated_cost_usd=stage2_cost,
                        input_tokens=sum(r.get('input_tokens') or 0 for r in baseline),
                        output_tokens=sum(r.get('output_tokens') or 0 for r in baseline)))
        metrics['providers'][m]=compiled
    write_json(OUT/'metrics.json',metrics)
    fig,axes=plt.subplots(2,2,figsize=(11,8),layout='constrained')
    for i,(m,values) in enumerate(metrics['providers'].items()):
        for j,stage in enumerate(('raw','final')):
            counts=values['all_300'][stage]['confusion_matrix']['counts']
            ax=axes[i,j]
            ax.imshow(counts,cmap='Blues',vmin=0,vmax=100)
            for y,row in enumerate(counts):
                for x,n in enumerate(row):
                    ax.text(x,y,str(n),ha='center',va='center',color='white' if n>55 else '#222')
            ax.set_xticks(range(4),['P1','P2','P3','No decision'])
            ax.set_yticks(range(3),['P1','P2','P3'])
            ax.set(title=f'{m.upper()} · {stage}', xlabel='Classification', ylabel='Provisional reference')
    fig.savefig(OUT/'confusion_matrices.png',dpi=165)
    plt.close(fig)
    def pct(x):
        return 'N/A' if x is None else f'{x:.1%}'
    lines=['# Stage 3B development results','',
           'One candidate was fixed from the Stage 3A diagnosis before model calls. All cases were exposed in Stage 2. '
           'The split is an internal check and all metrics compare against provisional programmatic labels.','',
           '| Cohort | Model | Stage 2 P1 recall | Raw P1 recall | Final P1 recall | Raw agreement | Final agreement | Final review | Accepted coverage |',
           '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    route_lines=['# Stage 3B routing analysis','',
                 'Independent reasons, the 0.85 priority-confidence floor, evidence gaps, inconsistent model criteria '
                 'and deadline overrides can route a case. Reasons overlap. Every deterministic override requires review.','']
    for m,values in metrics['providers'].items():
        for subset in subsets:
            cell=values[subset]; raw=cell['raw']; final=cell['final']
            rates=[cell['stage2']['p1_recall'],raw['p1_recall'],final['p1_recall'],raw['overall_accuracy'],
                   final['overall_accuracy'],final['human_review']['rate'],final['high_confidence_accepted_coverage']]
            lines.append('| '+' | '.join([f'{subset.replace("_"," ")} ({len(subsets[subset])})',m,*(pct(r) for r in rates)])+' |')
        route_lines += [f'## {m}', '', 'Reasons across all cases', '',
                        *(f'- {key.replace("_"," ")} · {n}' for key,n in sorted(values['operational']['routing_reasons'].items())), '']
    lines+=['','## All-case detail','']
    for m,values in metrics['providers'].items():
        cell=values['all_300']; raw=cell['raw']; f=cell['final']; ops=values['operational']
        lines += [f'**{m}** raw P1 precision {pct(raw["p1_precision"])} with {raw["p1_to_p2"]} P1-to-P2 '
                  f'and {raw["p1_to_p3"]} P1-to-P3 errors. Raw macro F1 {raw["macro_f1"]:.3f}. '
                  f'Final P1 precision {pct(f["p1_precision"])} after {f["overrides"]} overrides, '
                  f'{f["incorrect_overrides_vs_provisional"]} differing from provisional references after override. '
                  f'Accepted agreement {pct(f["accuracy_on_accepted_predictions"])}. '
                  f'Median/p95 latency {ops["median_ms"]:.0f}/{ops["p95_ms"]:.0f} ms. '
                  f'{ops["input_tokens"]:,} input and {ops["output_tokens"]:,} output tokens. '
                  f'Known-usage estimated cost ${ops["estimated_cost_usd"]:.5f}. '
                  f'{ops["errors"]} errors and {len(ops["missing_ids"])} unattempted cases. '
                  f'Stage 2 median/p95 was {ops["stage2"]["median_ms"]:.0f}/{ops["stage2"]["p95_ms"]:.0f} ms '
                  f'with estimated known-usage cost ${ops["stage2"]["estimated_cost_usd"]:.5f}.','']
    lines += [f'Execution wall time {metrics["total_execution_seconds"]:.1f} seconds. '
              f'Extraction plus policy selection took {sum(prep):.1f} ms across 300 payloads. Public rate estimates are inherited from Stage 2.','',
              '[Per-class metrics and Stage 2 deltas](metrics.json) · [Confusion matrices](confusion_matrices.png) · [Routing counts](routing_analysis.md)']
    (OUT/'development_results.md').write_text('\n'.join(lines)+'\n')
    (OUT/'routing_analysis.md').write_text('\n'.join(route_lines)+'\n')
