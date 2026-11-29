import csv
import json
import os
from collections import Counter
from pathlib import Path
from benchmark.metrics import measure
from app.services.priority_classifier import LABELS


def write_reports(output,ids,texts,refs,jev,llm,*,mode,split,audit,estimate):
    output=Path(output);output.mkdir(exist_ok=True,parents=True)
    mock=mode=='mock'
    metrics=dict(execution_mode=mode,real_benchmark_status='NOT_RUN_AWAITING_COST_APPROVAL' if mock else 'SMOKE_ONLY_NOT_HELD_OUT_BENCHMARK' if mode=='smoke' else 'executed',
        results_are_mock_fixtures=mock,label_validation_status='provisional synthetic labels; not independently validated',
        split_name='development_smoke' if mode=='smoke' else 'held_out_exploratory',evaluated_ids=ids,
        confidence_caveat='Jev provider confidence and LLM self-reported confidence are uncalibrated here and not comparable; neither is measured accuracy.',
        jev=measure(ids,refs,jev,estimate['rates']['jev']),llm=measure(ids,refs,llm,estimate['rates']['llm']))
    (output/'metrics.json').write_text(json.dumps(metrics,indent=2,sort_keys=True)+'\n')
    ja={r['case_id']:r for r in jev};la={r['case_id']:r for r in llm};errors=[]
    categories={'renewal_proof':'deadline_interpretation','renewal_review':'submitted_evidence_vs_missing',
        'application_clock':'application_processing_deadline','coverage_gap':'coverage_gap','medication_access':'coverage_related_access',
        'reconsideration':'procedural_reconsideration','threshold_boundary':'income_boundary_ambiguity',
        'variable_income':'income_budget_ambiguity','income_conflict':'conflicting_information',
        'household_change':'household_change','housing_barrier':'documentation_and_contact_barrier',
        'language_barrier':'accessibility_barrier','unknown_deadline':'unknown_deadline','extended_deadline':'extension_replaces_original_deadline',
        'electronic_match':'electronic_verification','ex_parte_question':'completed_ex_parte','income_components':'income_countability',
        'separate_return_spouse':'household_composition','zero_income':'zero_income_verification','status_opportunity':'verification_opportunity'}
    for cid in ids:
        a=refs[cid];j=ja.get(cid,{});l=la.get(cid,{})
        wrong=[name for name,p in [('jev',j),('llm',l)] if p.get('status')=='error' or p.get('predicted_priority')!=a['provisional_priority']]
        if wrong:
            errors.append(dict(case_id=cid,narrative=texts[cid],reference_label=a['provisional_priority'],
                jev_prediction=j.get('predicted_priority'),llm_prediction=l.get('predicted_priority'),
                jev_confidence=j.get('confidence'),llm_confidence=l.get('confidence'),
                jev_status=j.get('status','missing'),llm_status=l.get('status','missing'),
                rubric_criteria=';'.join(a['criterion_ids']),policy_rule_references=';'.join(f"{r['rule_id']}@{r['version']}" for r in a['policy_rule_refs']),
                error_category=categories.get(a['scenario_family'],'other'),wrong_models=';'.join(wrong),
                execution_mode=mode,category_basis='Scenario-derived review tag; not a proven causal explanation'))
    columns=['case_id','narrative','reference_label','jev_prediction','llm_prediction','jev_confidence','llm_confidence','jev_status','llm_status','rubric_criteria','policy_rule_references','error_category','wrong_models','execution_mode','category_basis']
    with (output/'errors.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader();w.writerows(errors)
    os.environ.setdefault('MPLCONFIGDIR','/tmp/cvrg-benchmark-matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
    for ax,name in zip(axes,['jev','llm']):
        matrix=metrics[name]['confusion_matrix']['counts']
        ax.imshow(matrix,cmap='Blues',vmin=0)
        ax.set_xticks(range(4),['P1','P2','P3','NO PRED']);ax.set_yticks(range(3),['P1','P2','P3'])
        ax.set_xlabel('Predicted');ax.set_ylabel('Reference');ax.set_title(name.upper())
        for i in range(3):
            for k in range(4):ax.text(k,i,str(matrix[i][k]),ha='center',va='center',color='white' if matrix[i][k]>max(max(row) for row in matrix)/2 else 'black')
    fig.suptitle('MOCK FIXTURES — NOT MODEL PERFORMANCE' if mock else 'LIVE DEVELOPMENT SMOKE — NOT HELD-OUT RESULTS' if mode=='smoke' else 'Agreement with provisional synthetic labels')
    fig.savefig(output/'confusion_matrix.png',dpi=150);plt.close(fig)
    patterns=Counter(e['error_category'] for e in errors)
    def display(v):return 'N/A' if v is None else f'{v:.4f}' if isinstance(v,float) else str(v)
    lines=['# CoverageSignal AI: Jev vs. LLM benchmark',
        '**MOCK PIPELINE VALIDATION ONLY — NO REAL MODEL PERFORMANCE CLAIMS. Paid held-out run awaits cost approval.**' if mock else '**DEVELOPMENT SMOKE ONLY — NOT A HELD-OUT BENCHMARK.**' if mode=='smoke' else '**Exploratory agreement with provisional synthetic labels.**',
        '## 1. Dataset and limitations',
        f'200 fictional Maryland MAGI adult cases: 50 applications, 150 renewals. This output uses {len(ids)} identical case IDs for both classifiers. Templates are repetitive; cases do not represent population prevalence. Children, pregnancy, alternate pathways and two current rules are not fully exercised.',
        '## 2. Label validation status',
        'References are generator-assigned operational priorities under rubric 0.1.0, not independent expert judgments. Structural consistency is not validation. These numbers measure synthetic-label agreement, not clinical, real-world operational or eligibility accuracy.',
        '## 3. Methodology',
        f"Fixed seed {split['seed']}; 14 connected template groups; development/test distributions: `{json.dumps(split['distributions'],sort_keys=True)}`. Generator branches and >=0.94 literal/masked trigram similarity are grouped before stratification. No selected near-duplicate pair or template group crosses the split. Known live-exposed groups are development-only.",
        f"Test scenario families: `{json.dumps(split['scenario_distributions']['test'],sort_keys=True)}`. This limited set cannot assess every policy/workflow pattern.",
        f"Audit: {len(audit['exact_duplicate_pairs'])} exact duplicate pairs, {len(audit['near_duplicate_pairs'])} near-duplicate pairs, {len(audit['identical_text_conflicting_labels'])} contradictory identical-text label pairs. Masked near pairs with differing labels: {audit['near_duplicate_pairs_with_different_labels']}; changed dates/amounts may intentionally change priority.",
        '**Possible contamination:** rubric and generator share a design history; cases were inspected before splitting, including manually inspected examples now in the exploratory test split (listed in data_audit.json). No evidence of classifier fine-tuning or Jev prompt tuning against all labels, but this is not a prospectively blind test. Freeze prompts and create a fresh, independently reviewed holdout.',
        'Model inputs contain only narrative and assessment date plus the same rubric definitions. The Jev implementation is frozen. LLM uses structured output, temperature=0 and zero retries; deterministic settings do not guarantee identical cloud outputs. Jev confidence is provider-reported; LLM confidence is self-reported. Neither is calibrated in this work, and a shared numeric threshold does not establish comparability.',
        'Denominators: all selected cases for raw-choice accuracy, recall and coverage, including missing/API errors. Abstained raw choices remain in raw metrics. Confusion matrices include NO_PREDICTION. Accepted accuracy excludes all review/abstention routes; empty denominators are null. Macro F1 includes all three classes; zero-division class scores are zero. p95 latency uses linear interpolation over attempted calls including failures.',
        '## 4. Jev vs. LLM results',
        '| Measure | Jev | LLM |','| --- | ---: | ---: |']
    for key in ['overall_accuracy','macro_f1','high_confidence_coverage','accepted_coverage','accuracy_on_accepted_predictions']:
        lines.append(f"| {key} | {display(metrics['jev'][key])} | {display(metrics['llm'][key])} |")
    for name in ['jev','llm']:
        m=metrics[name]
        lines += [f'### {name.upper()} class-level results','| Priority | Precision | Recall | F1 | Support |','| --- | ---: | ---: | ---: | ---: |']
        for label in LABELS:
            c=m['per_class'][label];lines.append(f"| {label} | {c['precision']:.4f} | {c['recall']:.4f} | {c['f1']:.4f} | {c['support']} |")
        lines.append(f"Human-review rate: {display(m['human_review']['rate'])}; abstention rate: {display(m['abstention']['rate'])}. API errors: {m['api_error_count']}; missing predictions: {m['missing_prediction_count']}.")
    lines += ['## 5. Urgent-case misprioritization and error analysis']
    for name in ['jev','llm']:
        u=metrics[name]['urgent_case_analysis']
        lines.append(f"{name.upper()}: P1→P3 {u['p1_as_p3_count']}/{u['p1_reference_count']} ({display(u['p1_as_p3_percentage_of_p1'])}%); P1→P2 {u['p1_as_p2_count']}; P1 without valid prediction {u['p1_no_prediction_count']}; accepted P1→P3 {u['accepted_p1_as_p3_count']}.")
    lines += [f'Error review tags: `{json.dumps(dict(patterns),sort_keys=True)}`.',
        'Tags describe scenarios, not proven failure causes. Inspect deadlines/extensions, submitted versus missing evidence, conflicting income, and actual versus assumed coverage gaps. Mock tags demonstrate the pipeline and cannot establish recurring provider failure patterns. Actual patterns require the approved held-out run and human case review.',
        '## 6. Latency and cost']
    for name in ['jev','llm']:
        m=metrics[name];lines.append(f"{name.upper()}: median {display(m['latency']['median_ms'])} ms; p95 {display(m['latency']['p95_ms'])} ms; estimated USD/1,000 attempted cases {display(m['cost']['estimated_cost_per_1000_attempted_cases_usd'])}. Billed cost is unknown. {'All timings/usage are fabricated fixtures in this report.' if mock else 'Estimates use reported tokens and configured public rates, not account invoices.'}")
    lines += [f"Preflight estimated total for the full paired held-out run: **${estimate['planning_estimated_total_usd']:.4f}**; conservative planning allowance **${estimate['approval_allowance_usd']:.4f}**. See `cost_estimate.json` for token assumptions, rates, model names and approval hash. These are not billing guarantees.",
        '## 7. Recommendations',
        '1. Obtain independent blinded labels/adjudication before treating references as ground truth.\n2. Generate a new held-out set with unseen scenario templates after freezing both prompts.\n3. Approve cost before paid benchmark execution; keep all failures visible.\n4. Tune prompts/thresholds only on development data, then evaluate once on the test split.\n5. Calibrate/validate each model’s confidence separately; inspect urgent false-low routes before deployment.\n6. Expand policy populations, household sizes, linguistic diversity and ambiguous cases after policy review.\n7. Group-aware resampling/uncertainty analysis and subgroup checks are future work; 40 related test cases do not support strong generalization claims.',
        'No frontend changes, publishing or automatic deployment were performed.']
    report='\n\n'.join(lines)+'\n'
    while '|\n\n|' in report: report=report.replace('|\n\n|','|\n|')
    (output/'benchmark_report.md').write_text(report)
    return metrics
