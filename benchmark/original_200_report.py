"""Report the original-200 retrospective from saved results."""
from collections import Counter
from statistics import median

from benchmark.metrics import LABELS, percentile
from benchmark.stage2_report import csv_write
from benchmark.stage3b_report import evaluate
from benchmark.stage3c_report import paired, wilson
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3c import ROOT, require


def pct(value):
    return 'N/A' if value is None else f'{value:.1%}'


def report(out,refs,spec):
    ids=sorted(refs)
    urgent=[i for i in ids if refs[i]['provisional_priority']==LABELS[0]]
    stage3c=read_json(ROOT/'benchmark/stage3c/v1.0.0/metrics.json')['providers']
    original_split=read_json(ROOT/'evaluation/splits.json')
    splits={'all_200':ids,'original_test_40':sorted(original_split['test_ids'])}
    data={m:rows(out/f'raw_{m}.jsonl') for m in ('jev','llm')}
    execution=read_json(out/'execution_inputs.json')
    payloads=execution['payloads']
    results=dict(case_count=len(ids),reference_distribution=spec['references'],
                 prior_stage3b_manifest_sha256=spec['frozen_stage3b_sha256'],
                 extraction=dict(task_found=sum(p['extracted_facts']['pending_task']['value'] is not None for p in payloads.values()),
                    operative_dates=sum(p['extracted_facts']['operative_deadline']['value'] is not None for p in payloads.values()),
                    supported_u1=sum((days:=p['extracted_facts']['days_remaining']['value']) is not None and days<=7 for p in payloads.values()),
                    median_ms=median(execution['preprocessing_ms'].values())),
                 elapsed_seconds=sum(s['elapsed_seconds'] for s in rows(out/'execution_sessions.jsonl')),providers={})
    indexed={m:{r['case_id']:r for r in raw} for m,raw in data.items()}
    errors=[]
    for m,records in data.items():
        input_hashes=spec['payload_sha256']
        require(len(records)==len(indexed[m]) and all(input_hashes[r['case_id']]==r['payload_sha256'] for r in records),
                'Checkpoint ID or evidence mismatch')
        subsets={}
        for name,cohort in splits.items():
            subsets[name] = {key:evaluate(cohort,refs,records,final=key=='final') for key in ('raw','final')}
        raw,final=(subsets['all_200'][k] for k in ('raw','final'))
        raw['p1_recall_wilson_95']=wilson(raw['confusion_matrix']['counts'][0][0],len(urgent))
        correct=sum(raw['confusion_matrix']['counts'][i][i] for i in range(3))
        raw['agreement_wilson_95']=wilson(correct,len(ids))
        final['incorrect_accepted_p1_downgrades']=sum(indexed[m].get(i,{}).get('accepted_priority') in LABELS[1:] for i in urgent)
        sample=[r['latency_ms'] for r in records]
        usage=[r['estimated_cost_usd'] for r in records if r.get('estimated_cost_usd') is not None]
        counts=dict(completed=sum(r.get('predicted_priority') in LABELS for r in records),
                    errors=sum(bool(r.get('error')) for r in records),missing=len(ids)-len(records),
                    cost=sum(usage) if usage else None,cost_records=len(usage),
                    median_ms=median(sample) if sample else None,p95_ms=percentile(sample,.95),
                    retries=sum(len(r['attempts'])-1 for r in records))
        by_criteria=Counter()
        p1_by_criterion={}
        for criterion in ('U1','U2','U3'):
            group=[cid for cid in urgent if criterion in refs[cid]['criterion_ids']]
            p1_by_criterion[criterion]=dict(reference_cases=len(group),
                raw_correct=sum(indexed[m].get(cid,{}).get('predicted_priority')==LABELS[0] for cid in group))
        raw['p1_by_criterion']=p1_by_criterion
        final['review_reasons']=Counter(reason for r in records for reason in r['review_reasons'])
        for cid,a in refs.items():
            rec=indexed[m].get(cid,{})
            if a['provisional_priority']!=rec.get('predicted_priority') or a['provisional_priority']!=rec.get('final_priority'):
                if a['provisional_priority']!=rec.get('predicted_priority'):
                    for c in a['criterion_ids']:
                        by_criteria[f'{c} → {rec.get("predicted_priority") or "no prediction"}']+=1
                errors.append(dict(model=m,case_id=cid,reference=a['provisional_priority'],reference_criteria=a['criterion_ids'],
                    scenario_family=a['scenario_family'],narrative=payloads[cid]['narrative'],raw=rec.get('predicted_priority'),
                    final=rec.get('final_priority'),accepted=rec.get('accepted_priority'),rationale=rec.get('rationale'),
                    review_reasons=rec.get('review_reasons')))
        subsets.update(operations=counts,errors_by_criterion=by_criteria,
            stage3c=dict(p1_recall=stage3c[m]['raw']['p1_recall'],agreement=stage3c[m]['raw']['overall_accuracy']))
        results['providers'][m]=subsets
        fields=('case_id','reference_priority','scenario_family','predicted_priority','criterion','final_priority',
                'accepted_priority','confidence','rationale','review_reasons','override_criterion','override_evidence',
                'latency_ms','estimated_cost_usd','error','attempts','returned_model')
        csv_write(out/f'predictions_{m}.csv',fields,[indexed[m].get(cid,{})|
                  dict(case_id=cid,reference_priority=refs[cid]['provisional_priority'],scenario_family=refs[cid]['scenario_family'])
                  for cid in ids])
    csv_write(out/'disagreements.csv',('model','case_id','reference','reference_criteria','scenario_family',
              'narrative','raw','final','accepted','rationale','review_reasons'),errors)
    results['raw_paired']=paired(ids,refs,indexed,'predicted_priority')
    write_json(out/'metrics.json',results)
    lines=['# Original 200-case retrospective','',
           'This run applies the frozen Stage 3B narrative-informed pipeline to the original Maryland MAGI cases. '
           'The 300 Stage 1E cases informed development of that pipeline. The run uses the frozen provider model versions.',
           '', 'The 200 reference labels are the original rubric v0.1.0 generator labels. '
           'The classifier retains rubric v0.2.0. This comparison uses previously evaluated synthetic data, '
           'and a score difference from Stage 3C can reflect case mix, narrative format and rubric version. '
           'Neither corpus has independently validated ground truth.','',
           f'Original reference distribution {dict(spec["references"])}.', '',
           '| Metric | Jev | GPT-4o-mini |', '| --- | ---: | ---: |']
    scores=results['providers']
    def row(label,render):
        lines.append('| '+' | '.join([label,*(render(v) for v in scores.values())])+' |')
    row('Completed cases',lambda v:f'{v["operations"]["completed"]}/200')
    row('Raw P1 recall',lambda v:f'{v["all_200"]["raw"]["confusion_matrix"]["counts"][0][0]}/{len(urgent)} ({pct(v["all_200"]["raw"]["p1_recall"])})')
    row('Raw P1 precision',lambda v:pct(v['all_200']['raw']['p1_precision']))
    row('Raw overall agreement',lambda v:pct(v['all_200']['raw']['overall_accuracy']))
    row('Raw macro F1',lambda v:f'{v["all_200"]["raw"]["macro_f1"]:.3f}')
    row('Final P1 recall',lambda v:pct(v['all_200']['final']['p1_recall']))
    row('Final overall agreement',lambda v:pct(v['all_200']['final']['overall_accuracy']))
    row('Safety overrides',lambda v:str(v['all_200']['final']['overrides']))
    row('Human review',lambda v:pct(v['all_200']['final']['human_review']['rate']))
    row('Accepted agreement',lambda v:f'{pct(v["all_200"]["final"]["accuracy_on_accepted_predictions"])} (n={v["all_200"]["final"]["accepted_count"]})')
    row('Estimated API cost',lambda v:f'${v["operations"]["cost"]:.5f}' if v['operations']['cost'] is not None else 'N/A')
    row('Stage 3C raw P1 recall',lambda v:pct(v['stage3c']['p1_recall']))
    row('Stage 3C raw agreement',lambda v:pct(v['stage3c']['agreement']))
    row('Original test 40 · raw agreement',lambda v:pct(v['original_test_40']['raw']['overall_accuracy']))
    lines += ['', '## Evidence and error patterns','',
              f'The frozen extractor found a pending task in {results["extraction"]["task_found"]}/200 original narratives '
              f'and supported an operative clock in {results["extraction"]["operative_dates"]}/200. '
              f'It found {results["extraction"]["supported_u1"]} urgent operative clocks. Stage 3C supported an operative date in all 200 cases. '
              'The extraction difference indicates a narrative-format or task-linking sensitivity. It does not independently show the original cases are harder or clearer.','']
    for m,v in scores.items():
        raw=v['all_200']['raw']
        matrix=raw['confusion_matrix']['counts']
        lines.append(f'- **{m}** classified {raw["p1_to_p2"]} P1 references as P2, {raw["p1_to_p3"]} as P3, '
                     f'and {matrix[1][2]} P2 references as P3. It predicted P1 on '
                     f'{sum(row[0] for row in matrix)} cases, including {matrix[1][0]+matrix[2][0]} false P1 choices. '
                     f'Errors or missing outputs for '
                     f'{v["operations"]["errors"]+v["operations"]["missing"]} cases. '
                     f'P1 recall by criterion ' + ', '.join(
                         f'{k} {cell["raw_correct"]}/{cell["reference_cases"]}'
                         for k,cell in raw['p1_by_criterion'].items()) + '.')
    if results['extraction']['task_found']==0:
        lines += ['', 'The original text commonly uses “Pending action:” and “The current action date is …”. '
                  'The frozen parser expects a different task-marker format and narrower clock wording. '
                  'The missing pending task independently requires review in the frozen router. Both models still '
                  'received the complete original narrative. See the saved evidence for each case.']
    lines += ['', '[Predictions for Jev](predictions_jev.csv) · [Predictions for GPT-4o-mini](predictions_llm.csv) · '
              '[Disagreements](disagreements.csv) · [Metrics](metrics.json) · [Input hashes and exact configuration](manifest.json)', '',
              'To reproduce the statistics from the saved responses, run `python -m scripts.run_original_200 --report-only` from the project root.']
    (out/'benchmark_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
