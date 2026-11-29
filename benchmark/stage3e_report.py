"""Render the Stage 3E regression and compare same-case Stage 3D outcomes."""
from collections import Counter

from benchmark.stage3d_report import pct, report as stage3d_layout
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3d import OUT as BASE


def report(out,cases,specification):
    stage3d_layout(out,cases,{'returned_models':specification['models']})
    old=read_json(BASE/'metrics.json')
    result=read_json(out/'metrics.json')
    refs={c['case_id']:c['reference_priority'] for c in cases}
    changes={}
    for m,new in result['providers'].items():
        baseline=old['providers'][m]
        previous={r['case_id']:r for r in rows(BASE/f'raw_{m}.jsonl')}
        current={r['case_id']:r for r in rows(out/f'raw_{m}.jsonl')}
        change=Counter()
        for cid,ref in refs.items():
            a=previous[cid]['predicted_priority']==ref
            b=current.get(cid,{}).get('predicted_priority')==ref
            change['wrong_to_right' if b and not a else 'right_to_wrong' if a and not b else
                   'both_correct' if a else 'both_wrong']+=1
        changes[m]=dict(stage3d=baseline,paired_raw_change=change)
    result.update(stage3d_same_case_comparison=changes,extraction_regression=read_json(out/'extraction_metrics.json'))
    write_json(out/'metrics.json',result)
    path=out/'validation_report.md'
    text=path.read_text()
    safety_patch=specification['extractor_version']=='1.1.0'
    title='Stage 3E-C safety patch regression' if safety_patch else 'Stage 3E-B extraction regression'
    text=text.replace('# Stage 3D logic-based validation results',f'# {title} results',1)
    text=text.replace('Both models used the unchanged Stage 3B pipeline.',
                      'Only task and deadline extraction changed. Both models used the frozen Stage 3B policy context, prompts, '
                      'thresholds, urgency check and review routing. This is a regression on the same Stage 3D cases.')
    text=text.replace('Differences from Stage 3C reflect different cases under the same pipeline.',
                      'Stage 3C is a separate case set and is included for context only.')
    text=text.replace('[Dataset checks](dataset_quality_report.md)','[Deadline regression rows](deadline_regression.csv)')
    stage='Stage 3E-C' if safety_patch else 'Stage 3E-B'
    lines=['','## Same-case comparison with Stage 3D','',
           f'| Model | Metric | Stage 3D | {stage} |','| --- | --- | ---: | ---: |']
    for m,v in result['providers'].items():
        baseline=changes[m]['stage3d']
        for label, fn in (
            ('Raw P1 recall',lambda x:pct(x['raw']['p1_recall'])),
            ('Raw P1 precision',lambda x:pct(x['raw']['p1_precision'])),
            ('Raw overall agreement',lambda x:pct(x['raw']['overall_accuracy'])),
            ('Raw macro F1',lambda x:f'{x["raw"]["macro_f1"]:.3f}'),
            ('Final P1 recall',lambda x:pct(x['final']['p1_recall'])),
            ('Final P1 precision',lambda x:pct(x['final']['p1_precision'])),
            ('Final agreement',lambda x:pct(x['final']['overall_accuracy'])),
            ('Overrides',lambda x:str(x['final']['overrides'])),
            ('Review rate',lambda x:pct(x['final']['human_review']['rate'])),
            ('Accepted agreement',lambda x:pct(x['final']['accuracy_on_accepted_predictions'])),
            ('Median latency',lambda x:f'{x["operations"]["median_ms"]:.0f} ms' if x['operations']['median_ms'] is not None else 'N/A'),
            ('Estimated API cost',lambda x:f'${x["operations"]["estimated_cost_usd"]:.5f}' if
             x['operations']['estimated_cost_usd'] is not None else 'N/A'),
        ):
            lines.append(f'| {m} | {label} | {fn(baseline)} | {fn(v)} |')
    lines += ['', 'Raw same-case changes are paired descriptively. The providers may vary between runs even with '
             'fixed settings. These results also reuse the development cases used to validate extraction.', '']
    for m,c in changes.items():
        counts=c['paired_raw_change']
        lines.append(f'- {m} changed {counts.get("wrong_to_right",0)} raw choices from wrong to correct '
                     f'and {counts.get("right_to_wrong",0)} from correct to wrong.')
    if safety_patch:
        audit=result['extraction_regression']['totals']
        lines += ['', '## Offline safety gate', '',
                  f'Correct deadline **{audit["correct_deadlines"]}/{audit["reference_deadlines"]}**. '
                  f'Deadline precision **{audit["correct_deadlines"]}/{audit["returned_deadlines"]}**. '
                  f'Extension linkage **{audit["correct_extensions"]}/{audit["reference_extensions"]}**. '
                  f'Correct urgency override eligibility **{audit["correct_override_eligibility"]}/200**. '
                  f'{audit["unresolved"]} cases remained unresolved.',
                  '', 'The exact Stage 3E-B appointment extension no longer supplies a deadline or override. '
                      'The valid processing counterpart still supplies the documented urgent date. '
                      'The full suite passed before this freeze and both providers started from new checkpoints.']
    lines+=['','[Offline extraction metrics](extraction_metrics.json) · [Deadline regression rows](deadline_regression.csv)']
    path.write_text(text+'\n'+'\n'.join(lines)+'\n')
