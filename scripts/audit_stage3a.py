"""Read frozen artifacts and provider responses. No classifier or provider imports."""
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date
from pathlib import Path

from benchmark.stage1d.policy import clock_findings, policy_findings
from scripts.generate_stage1d_development import expected_priority

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'benchmark/stage1e/v1.0.0'
RUN = ROOT / 'benchmark/stage2/v1.0.0'
OUT = ROOT / 'benchmark/stage3a/v1.0.0'
P1, P2, P3 = 'P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE'
MODELS = 'jev', 'llm'


def data(path):
    return json.loads(path.read_text())


def indexed(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    by_id = {row['case_id']: row for row in rows}
    assert len(rows) == len(by_id) == 300
    return by_id


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def content_hash(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def write_csv(path, records):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    required = data(DATA / 'manifest.json')
    assert all(file_hash(DATA / name) == digest for name, digest in required['output_sha256'].items())
    manifest = data(RUN / 'request_manifest.json')
    assert file_hash(DATA / 'manifest.json') == manifest['dataset_manifest_sha256']
    assert file_hash(ROOT / 'scripts/run_stage2_benchmark.py') == manifest['runner_sha256']
    frozen = DATA / 'frozen'
    config = data(frozen / 'arm-b.json')
    assert manifest['config'] == config
    assert all(file_hash(frozen / name) == digest for name, digest in config['prompt_sha256'].items())
    for part in ('jev_priority', 'jev_review'):
        assert manifest['prompts'][part] == (frozen/f'arm-b-{part}.txt').read_text()
    assert manifest['prompts']['jev_rationale'].endswith(manifest['prompts']['jev_priority'])
    assert manifest['prompts']['llm_system'] == (frozen/'arm-b-llm_system.txt').read_text().replace(
        'Return no explanation or eligibility decision.',
        'Return a brief classification rationale grounded in the supplied facts. Do not return an eligibility decision.')
    assert all((frozen/'rubric.md').read_text() in p for p in manifest['prompts'].values())
    cases, refs = (indexed(DATA / f'{name}.jsonl') for name in ('cases', 'annotations'))
    predictions = {m: indexed(RUN / f'raw_{m}.jsonl') for m in MODELS}
    assert cases.keys() == refs.keys() == manifest['input_sha256'].keys()
    assert all(p.keys() == refs.keys() for p in predictions.values())
    catalog = data(frozen / 'maryland_magi_rules.json')
    rules = {rule['rule_id']: rule for rule in catalog['rules']}
    routing = {m: Counter() for m in MODELS}
    reference_review_matrix = {m: Counter() for m in MODELS}
    policy = Counter()
    policy_dates = Counter()
    date_only = Counter()
    both_miss = Counter()
    criterion = {m: {} for m in MODELS}
    scenario = {m: {} for m in MODELS}
    matrices = {m: Counter() for m in MODELS}
    agreement = Counter()
    urgent_by_cohort = {m: Counter() for m in MODELS}
    missed_jev_rationale = Counter()
    flags, p1_rows, case_stats = [], [], []
    scores = {m: Counter() for m in MODELS}
    for cid, case in sorted(cases.items()):
        a = refs[cid]
        ref = a['provisional_priority']
        codes = a['criterion_ids']
        clock = clock_findings(case, policy_findings(case, catalog))
        findings = policy_findings(case, catalog)
        assert expected_priority(case, clock) == (ref, codes), cid
        assert [{k: f[k] for k in ('rule_id', 'version', 'status')} for f in findings] == a['policy_rule_refs'], cid
        assert a['human_review_required'] == bool(a['human_review_reasons']), cid
        selected = []
        for f in findings:
            item = {k: f[k] for k in ('rule_id', 'version', 'status', 'effective_date', 'sources')}
            if f['status'] in {'historical_reference', 'dated_policy_in_scope', 'federal_scope_confirmed',
                               'policy_interpretation_unresolved'}:
                item.update({k: rules[f['rule_id']][k] for k in ('summary', 'limitations')})
            selected.append(item)
            policy[f['status']] += 1
            policy_dates['specified' if f['effective_date'] else 'null'] += 1
        evidence = {k: case[k] for k in ('narrative', 'assessment_date')} | {'policy_findings': selected}
        assert content_hash(evidence) == manifest['input_sha256'][cid]
        cohort = '2027' if case['assessment_date'].startswith('2027') else '2026'
        informative = sum('summary' in f for f in selected)
        if not informative:
            date_only[cohort] += 1
        labels = {}
        records = {m: predictions[m][cid] for m in MODELS}
        for m, r in records.items():
            assert r['input_sha256'] == manifest['input_sha256'][cid]
            assert r['confidence_threshold'] == config[m]['confidence_threshold'] == .85
            if m == 'jev':
                raw = r['response']['answers']
                assert raw['priority']['choice'] == r['predicted_priority']
                assert raw['priority']['confidence'] == r['confidence']
                assert raw['review']['confidence'] == r['review_confidence']
                assert raw['priority']['probabilities'] == r['probabilities']
                scores[m]['confidence_not_equal_to_selected_probability'] += not math.isclose(
                    r['confidence'], r['probabilities'][r['predicted_priority']])
                declared_review = raw['review']['choice'] == 'review_required'
                tie = sum(math.isclose(p, r['probabilities'][r['predicted_priority']], abs_tol=1e-9)
                          for p in r['probabilities'].values()) > 1
                uncertain = r['review_confidence'] < .85
            else:
                raw = json.loads(r['response']['content'])
                assert raw['priority'] == r['predicted_priority'] and raw['confidence'] == r['confidence']
                declared_review = raw['human_review_required']
                tie = uncertain = False
            low = r['confidence'] < .85
            expected_flags = {name for name, found in (
                ('below_threshold', low), ('tied_priority_probabilities', tie),
                ('rubric_special_review_predicted', declared_review), ('uncertain_review_prediction', uncertain),
            ) if found}
            assert expected_flags == set(r['human_review_reasons'])
            assert r['abstained'] == (low or tie)
            assert r['human_review_required'] == bool(expected_flags)
            assert r['accepted_priority'] == (None if expected_flags else r['predicted_priority'])
            routing[m].update(expected_flags)
            routing[m]['at_threshold'] += r['confidence'] == .85
            routing[m]['special_review_only'] += expected_flags == {'rubric_special_review_predicted'}
            routing[m]['high_confidence'] += not low
            reference_review_matrix[m]['generated_review_yes' if a['human_review_required'] else 'generated_review_no'] += 1
            labels[m] = r['predicted_priority']
            matrices[m][f'{ref}/{labels[m]}'] += 1
            for code in codes:
                criterion[m].setdefault(code, Counter())[labels[m]] += 1
            if ref == P1:
                urgent_by_cohort[m][f'{cohort}/{labels[m]}'] += 1
                if m == 'jev' and labels[m] != P1:
                    missed_jev_rationale[r['response']['answers']['rationale']['choice']] += 1
                for s in a['scenario_types']:
                    scenario[m].setdefault(s, Counter())[labels[m]] += 1
        misses = [m for m in MODELS if labels[m] != ref]
        agreement['same_choice' if labels['jev'] == labels['llm'] else 'different_choice'] += 1
        agreement['both_wrong' if len(misses) == 2 else 'both_correct' if not misses else misses[0]+'_only_wrong'] += 1
        case_stats.append(dict(case_id=cid, reference=ref, jev=labels['jev'], llm=labels['llm'],
                               outcome='both_wrong' if len(misses) == 2 else misses[0]+'_only_wrong' if misses else 'both_correct'))
        if ref == P1:
            outcome = 'both_missed' if len(misses) == 2 else misses[0]+'_only_missed' if misses else 'both_correct'
            both_miss[outcome] += 1
        narrative = case['narrative']
        operative = [c for c in clock if c['status'] == 'operative']
        earliest = min(operative, key=lambda c: c['calendar_days'], default=None)
        assert all(c['date'] in narrative for c in (*case['clocks'], *case['access_events']) if c['date'])
        if codes == ['U2']:
            assert 'coverage as interrupted' in narrative and 'pending correction can address it' in narrative
        if codes == ['U3']:
            assert 'coverage verification prevents delivery' in narrative
        days = earliest['calendar_days'] if earliest else ''
        family = a['scenario_template']
        issues = []
        if cohort == '2027':
            issues.append(('policy_scope', 'No ordinary policy summaries were supplied. Work scope remains unresolved.'))
        if 'U1' in codes and family in {'tribal_program_record_source','education_term_pause','benefit_program_code_mismatch'}:
            issues.append(('deadline_task_link', 'The named task centers on work/exclusion records. The narrative gives a separate ordinary renewal date without a concrete renewal deliverable tying the task to that date.'))
        if 'U1' in codes and family in {'batch_import_acknowledgement','paired_address_notice_calendar'}:
            issues.append(('deadline_task_link', 'Multiple tasks or clocks are present. Confirm which unfinished action must be completed by the ordinary renewal deadline.'))
        if 'U1' in codes and case['administrative_context']['workflow'] == 'application':
            issues.append(('processing_target_scope', 'The agency’s decision target is date-supported. Confirm the link from the worker’s reconciliation action to the pending application decision.'))
        if ref == P3 and family in {'parental_home_return','guardianship_record_partition','returned_forwarded_letter',
                                    'temporary_absence_cross_state','duplicate_contract_payment','benefit_program_code_mismatch',
                                    'payroll_reversal','volunteer_stipend_breakout','unpaid_leave_return',
                                    'safe_alternate_contact','shared_custody_translation_slot'}:
            issues.append(('resolved_vs_pending', 'Routine branch says a route or record was resolved, while the opening or pending action still suggests an unresolved verification, barrier or correction.'))
        if a['human_review_required'] and any(f['rule_id']=='MD-F02' and f['status']=='maryland_transition_unresolved' for f in findings):
            issues.append(('independent_policy_review', 'Human review may be warranted for the work question. It supplies no coverage-critical deadline.'))
        for issue, reason in issues:
            flags.append(dict(case_id=cid, reference_priority=ref, criterion=' '.join(codes), scenario_template=family,
                              issue=issue, basis=reason, jev=labels['jev'], llm=labels['llm'], narrative=narrative))
        if ref == P1 and misses:
            p1_rows.append(dict(case_id=cid, error_group=outcome, criterion=' '.join(codes),
                                scenario_types='; '.join(a['scenario_types']), scenario_template=family,
                                assessment_date=case['assessment_date'], operative_date=earliest['date'] if earliest else '',
                                operative_days=days, issues='; '.join(x[0] for x in issues),
                                jev=labels['jev'], llm=labels['llm'], jev_rationale=records['jev']['rationale'],
                                llm_rationale=records['llm']['rationale'], narrative=narrative))
    write_csv(OUT/'p1_disagreements.csv', p1_rows)
    write_csv(OUT/'reference_label_audit.csv', flags)
    write_csv(OUT/'case_outcomes.csv', case_stats)
    summary = dict(reconstructed_request_hash_matches=600, structured_rubric_matches=300,
                   p1_overlap=both_miss, confusion=matrices, criteria=criterion, p1_scenarios=scenario,
                   mutual_agreement=agreement, routing=routing, policy_findings=policy, policy_dates=policy_dates,
                   cases_without_policy_summaries=date_only, reference_review=reference_review_matrix,
                   confidence=scores, p1_choices_by_cohort=urgent_by_cohort,
                   missed_p1_jev_rationale=missed_jev_rationale, flagged_case_count=len({r['case_id'] for r in flags}),
                   flagged_rows=Counter(r['issue'] for r in flags))
    (OUT/'diagnostic_counts.json').write_text(json.dumps(summary, indent=2, sort_keys=True)+'\n')
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == '__main__':
    run()
