"""Produce local Stage 2 artifacts from durable provider checkpoints."""
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from benchmark.metrics import LABELS, measure
from scripts.generate_maryland_dataset import digest
from scripts.generate_stage1e_benchmark import rows, write_json

LIMITATION = ('Reference priorities were generated programmatically using a deterministic P1/P2/P3 rubric applied '
              'to structured synthetic case facts. Reported classification metrics measure agreement with these '
              'reference labels, not agreement with independently assigned human labels.')
PREDICTION_FIELDS = (
    'case_id', 'reference_priority', 'status', 'requested_model', 'returned_model', 'predicted_priority',
    'accepted_priority', 'confidence', 'confidence_threshold', 'review_confidence', 'abstained',
    'human_review_required', 'human_review_reasons', 'rationale', 'rationale_kind', 'latency_ms',
    'request_latency_ms', 'input_tokens', 'output_tokens', 'estimated_cost_usd', 'error_code',
    'http_status', 'retry_count', 'evaluated_at', 'input_sha256',
)


def csv_write(path, fields, records):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in records:
            writer.writerow({field: (json.dumps(row[field], ensure_ascii=False) if isinstance(row.get(field), (dict, list))
                                     else row.get(field)) for field in fields})


def pct(rate):
    return 'Unavailable' if rate is None else f'{rate:.1%}'


def dollars(value):
    return 'Unavailable' if value is None else f'${value:.5f}'


def report(output, refs, config, manifest, release):
    ids = sorted(refs)
    sessions = rows(output / 'execution_sessions.jsonl')
    result = {'dataset_count': len(ids), 'elapsed_seconds': sum(s['elapsed_seconds'] for s in sessions),
              'execution_sessions': sessions, 'models': {}, 'reference': 'provisional_deterministic_synthetic'}
    disagreements = []
    for provider in ('jev', 'llm'):
        source = output / f'raw_{provider}.jsonl'
        predictions = rows(source) if source.exists() else []
        by_id = {r['case_id']: r for r in predictions}
        cells = measure(ids, refs, predictions, None)
        cells['requested_model'] = config[provider]['model']
        cells['returned_models'] = sorted({r['returned_model'] for r in predictions if r.get('returned_model')})
        choices = [r for r in predictions if r.get('predicted_priority') in LABELS and r['status'] != 'error']
        wrong = [r for r in choices if r['predicted_priority'] != refs[r['case_id']]['provisional_priority']]
        cells['completed_classifications'] = len(choices)
        cells['reference_agreement_count'] = len(choices) - len(wrong)
        cells['disagreements'] = dict(count=len(wrong), rate_of_cases=len(wrong)/len(ids),
                                     rate_of_choices=len(wrong)/len(choices) if choices else None)
        cells['missing_or_failure_ids'] = [cid for cid in ids if cid not in by_id or by_id[cid]['status'] == 'error']
        cells['api_errors_by_type'] = Counter(r.get('error_code') for r in predictions if r['status'] == 'error')
        cells['retry_attempts'] = sum(r['retry_count'] for r in predictions)
        cells['api_failure_rate'] = cells['api_error_count']/len(ids)
        cells['unattempted_rate'] = cells['missing_prediction_count']/len(ids)
        cells['successful_abstentions'] = dict(count=sum(r['abstained'] for r in choices),
                                              rate=sum(r['abstained'] for r in choices)/len(ids))
        cells['high_confidence_count'] = round(cells['high_confidence_coverage']*len(ids))
        cells['disagreements_by_scenario_type'] = {
            scenario: {
                'cases': (n := sum(scenario in ref['scenario_types'] for ref in refs.values())),
                'disagreements': (k := sum(scenario in refs[r['case_id']]['scenario_types'] for r in wrong)),
                'rate': k/n,
            } for scenario in sorted({s for ref in refs.values() for s in ref['scenario_types']})
        }
        p1 = [cid for cid in ids if refs[cid]['provisional_priority'] == 'P1_URGENT']
        urgent = cells['urgent_case_analysis']
        urgent.update(p1_recall=cells['per_class']['P1_URGENT']['recall'],
                      p1_as_p1_count=cells['confusion_matrix']['counts'][0][0],
                      p1_routed_to_review_count=sum(by_id.get(cid, {}).get('human_review_required') is True for cid in p1),
                      p1_lower_priority_accepted_count=sum(by_id.get(cid, {}).get('accepted_priority') in LABELS[1:] for cid in p1))
        urgent.update({key.removesuffix('_count')+'_rate': count/len(p1)
                       for key, count in list(urgent.items()) if key.endswith('_count')})
        costs = [r['estimated_cost_usd'] for r in predictions if r.get('estimated_cost_usd') is not None]
        total = sum(costs) if costs else None
        cells['cost'] = dict(total_estimated_known_usage_usd=total, measured_billed_usd=None,
                             cases_with_estimable_usage=len(costs), cases_without_estimable_usage=len(ids)-len(costs),
                             estimated_usd_per_1000_cases=total*1000/len(ids) if len(costs) == len(ids) else None,
                             rates_per_million={'input': manifest['prices_per_million'][provider][0],
                                                'output': manifest['prices_per_million'][provider][1]})
        result['models'][provider] = cells
        csv_write(output/f'predictions_{provider}.csv', PREDICTION_FIELDS,
                  [dict(case_id=cid, status='unattempted') | by_id.get(cid, {}) |
                   {'reference_priority': refs[cid]['provisional_priority']} for cid in ids])
        disagreements.extend(dict(provider=provider, case_id=r['case_id'], predicted_priority=r['predicted_priority'],
            reference_priority=refs[r['case_id']]['provisional_priority'], accepted_priority=r['accepted_priority'],
            scenario_types=refs[r['case_id']]['scenario_types'], rationale=r.get('rationale')) for r in wrong)
    csv_write(output/'disagreements.csv', ('provider', 'case_id', 'reference_priority', 'predicted_priority',
              'accepted_priority', 'scenario_types', 'rationale'), disagreements)
    known_totals = [model['cost']['total_estimated_known_usage_usd'] for model in result['models'].values()]
    result['combined_estimated_known_usage_usd'] = sum(cost for cost in known_totals if cost is not None) if any(
        cost is not None for cost in known_totals
    ) else None
    write_json(output/'metrics.json', result)

    names = {'jev': 'Jev', 'llm': 'GPT-4o-mini'}
    models = result['models']
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    for (provider, model), ax in zip(models.items(), axes, strict=True):
        counts = model['confusion_matrix']['counts']
        ax.imshow(counts, cmap='Blues', vmin=0, vmax=100)
        for i, row in enumerate(counts):
            for j, count in enumerate(row):
                ax.text(j, i, str(count), ha='center', va='center', color='white' if count > 55 else '#172033')
        ax.set_xticks(range(4), ['P1', 'P2', 'P3', 'No prediction'])
        ax.set_yticks(range(3), ['P1', 'P2', 'P3'])
        ax.set(xlabel='Raw model choice', ylabel='Provisional reference', title=names[provider])
    fig.savefig(output/'confusion_matrices.png', dpi=180)
    plt.close(fig)

    def duration(value):
        return 'Unavailable' if value is None else f'{value:,.0f} ms'

    lines = [
        '# CoverageSignal AI Stage 2 summary', '',
        LIMITATION, '',
        '| Metric | Jev | GPT-4o-mini |', '| --- | ---: | ---: |',
    ]
    for label, fn in (
        ('Completed classifications', lambda m: f'{m["completed_classifications"]}/300'),
        ('P1 recall', lambda m: f'{m["urgent_case_analysis"]["p1_as_p1_count"]}/100 ({pct(m["urgent_case_analysis"]["p1_recall"])})'),
        ('Overall reference agreement', lambda m: f'{m["reference_agreement_count"]}/300 ({pct(m["overall_accuracy"])})'),
        ('Macro F1', lambda m: f'{m["macro_f1"]:.3f}'),
        ('High-confidence coverage', lambda m: f'{m["high_confidence_count"]}/300 ({pct(m["high_confidence_coverage"])})'),
        ('Median latency', lambda m: duration(m['latency']['median_ms'])),
        ('Estimated cost of known usage', lambda m: dollars(m['cost']['total_estimated_known_usage_usd'])),
        ('Estimated cost per 1,000', lambda m: dollars(m['cost']['estimated_usd_per_1000_cases'])),
    ):
        lines.append('| ' + ' | '.join([label, *(fn(m) for m in models.values())]) + ' |')
    lines += ['', 'Jev confidence and the LLM’s uncalibrated self-reported confidence have different meanings. '
              'Cost estimates use reported token usage and public rates. Billed costs were unavailable.', '',
              'The cases are synthetic and artificially balanced. Reference labels are pending independent human validation. '
              'The comparison does not establish real-world Medicaid eligibility accuracy. Unresolved policy questions remain outside the validated scope.', '']
    (output/'summary.md').write_text('\n'.join(lines), encoding='utf-8')
    detailed = ['# CoverageSignal AI Stage 2 benchmark report', *lines[1:],
                f'Total wall time for recorded execution sessions was {result["elapsed_seconds"]:.1f} seconds. '
                f'Combined estimated cost of known usage was {dollars(result["combined_estimated_known_usage_usd"])}.', '',
                '![Confusion matrices](confusion_matrices.png)', '']
    for provider, model in models.items():
        u = model['urgent_case_analysis']
        detailed += [
            f'## {names[provider]}', '',
            f'Requested model `{model["requested_model"]}`. Returned model IDs '
            f'{", ".join(model["returned_models"]) or "unavailable"}.', '',
            f'- True P1 routed as P1 **{u["p1_as_p1_count"]}/100**. Routed as P2 **{u["p1_as_p2_count"]}/100**, '
            f'as P3 **{u["p1_as_p3_count"]}/100**, and without a prediction **{u["p1_no_prediction_count"]}/100**.',
            f'- True P1 routed for human review **{u["p1_routed_to_review_count"]}/100**. '
            f'Accepted at a lower priority **{u["p1_lower_priority_accepted_count"]}/100**.',
            f'- Raw disagreements **{model["disagreements"]["count"]}** ({pct(model["disagreements"]["rate_of_cases"])} of all cases). '
            f'API or response failures **{model["api_error_count"]}** ({pct(model["api_failure_rate"])}). '
            f'Unattempted **{model["missing_prediction_count"]}** ({pct(model["unattempted_rate"])}).',
            f'- Human review **{model["human_review"]["count"]}/300** ({pct(model["human_review"]["rate"])}). '
            f'Successful model choices with abstention **{model["successful_abstentions"]["count"]}/300** '
            f'({pct(model["successful_abstentions"]["rate"])}). '
            f'Agreement among **{model["accepted_count"]}** accepted cases was **{pct(model["accuracy_on_accepted_predictions"])}**.',
            f'- P95 latency **{duration(model["latency"]["p95_ms"])}**. '
            f'Retries **{model["retry_attempts"]}**. Cost could be estimated for **{model["cost"]["cases_with_estimable_usage"]}/300** cases.',
            '', '| Priority | Precision | Recall | F1 |', '| --- | ---: | ---: | ---: |',
        ]
        detailed.extend(f'| {label} | {pct(p["precision"])} | {pct(p["recall"])} | {pct(p["f1"])} |'
                        for label, p in model['per_class'].items())
        detailed += ['', '| Scenario type | Raw disagreements | Cases | Rate |', '| --- | ---: | ---: | ---: |']
        detailed.extend(f'| {s.replace("_", " ")} | {p["disagreements"]} | {p["cases"]} | {pct(p["rate"])} |'
                        for s, p in model['disagreements_by_scenario_type'].items())
        detailed += ['', 'Scenarios overlap because the cases are multi-factor. See [metrics.json](metrics.json) for incomplete case IDs and detailed counts.', '']
    (output/'benchmark_report.md').write_text('\n'.join(detailed), encoding='utf-8')
    method = f'''# Stage 2 benchmark methodology

## Dataset and model inputs

The evaluation used the 300 Stage 1E v1.0.0 cases with 100 references in each priority class. Stage 1E manifest SHA-256 was `{digest(release/'manifest.json')}`. The [Stage 1E manifest](../../stage1e/v1.0.0/manifest.json) provides the per-file hashes and the [frozen catalog](../../stage1e/v1.0.0/frozen/maryland_magi_rules.json) provides rule references, dates and limitations. The input hashes and exact request configuration are in the [request manifest](request_manifest.json).

Both models received identical case narrative, assessment date and policy-rule findings, with rubric v0.2.0 in the instructions. Policy applicability was selected with the existing Stage 1D checks. The payload included rule IDs, versions, applicability status, effective dates and sources. Catalog summaries and limitations were included when supported in scope or unresolved in the contemporaneous snapshot. Case-specific clock findings, trigger dates from hidden facts, reference annotations and precomputed priorities were excluded. Unresolved Maryland work enforcement remained unresolved.

## Providers and execution

The frozen Arm B provider settings and 0.85 routing threshold were retained. This run adapts Arm B by excluding structured case clock findings and including scoped catalog summaries. It also requests a brief rationale as authorized for Stage 2. GPT-4o-mini returns one short evidence-grounded sentence via a strict output schema. Jev’s SDK does not return free text for a Choice, so Jev independently selects a brief rationale category in the same request. Its rationale choice does not change its priority or routing. See the [exact prompts and schemas](request_manifest.json).

The first evaluated case doubled as the connectivity check. Per-provider concurrency was capped at three. The runner allowed up to two retries on 429 and 503 responses, waiting 2 and 4 seconds. Checkpointed rows are skipped on resume. An interrupted in-flight request may have reached its provider before the client persisted a response. API status failures and available token usage are retained in the raw local checkpoints.

Confidence coverage counts raw valid choices at or above 0.85 over all cases. Jev also abstains for tied priority probabilities and refers low-confidence or affirmative special-review decisions. The LLM’s confidence is self-reported and uncalibrated. Its affirmative special-review decisions also prevent acceptance. Errors and successful abstentions are reported separately. Raw choices are scored even when the model abstains or routes to review. Missing choices reduce overall agreement and recall. Latency includes failed attempts and retry waits in each case. Agreement among accepted decisions uses only accepted decisions. Cost is estimated for usage returned by the providers, at [TypeSafe public rates]({manifest['price_sources']['jev']}) and [OpenAI public rates]({manifest['price_sources']['llm']}), with no cache discount.

## Reproduce locally

From the CoverageSignal project root, verify the dataset offline with `python -m scripts.generate_stage1e_benchmark --verify benchmark/stage1e/v1.0.0`. The live runner is `python -m scripts.run_stage2_benchmark`. It uses configured provider credentials and resumes the existing checkpoints when the request manifest matches. A fresh output directory would make new paid calls.

{LIMITATION}

The dataset is synthetic and artificially balanced. Its reference labels remain pending independent human validation. Real-world Medicaid eligibility accuracy and unresolved policy questions are outside the validated scope.
'''
    (output/'methodology.md').write_text(method, encoding='utf-8')
