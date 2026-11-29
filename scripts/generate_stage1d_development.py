"""Generate and validate the 30-case Stage 1D development package offline."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from benchmark.stage1d.policy import clock_findings, iso_date, policy_findings
from benchmark.stage1d.scenarios import PRIORITIES, REVIEW, SCENARIO_TYPES, development_scenarios
from scripts.generate_maryland_dataset import ROOT, digest, write_jsonl
from scripts.validate_maryland_dataset import require, rows

RELEASE = ROOT / 'benchmark/stage1d/v0.2.0'
CATALOG = ROOT / 'policy/maryland_magi_rules.json'
LEGACY = ROOT / 'benchmark/held_out/v1.0.0/frozen/configuration.json'
FORBIDDEN = re.compile(r'\b(?:P[123]_[A-Z]+|[UTR][1-4]|H0[1-7]_[A-Z_]+)\b')
INPUT_FIELDS = {'A': ['narrative', 'assessment_date'], 'B': ['narrative', 'assessment_date', 'policy_findings']}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')


def expected_priority(case, clocks):
    """Check authored expected labels against the written operational bands."""
    urgent, priority = [], []
    operative = [clock['calendar_days'] for clock in clocks if clock['status'] == 'operative']
    earliest = min(operative, default=None)
    if earliest is not None and earliest <= 7:
        urgent.append('U1')
    if earliest is not None and 8 <= earliest <= 30:
        priority.append('T1')
    tasks = {task['id'] for task in case['tasks'] if task['state'] == 'pending'}
    if case['coverage_status'] == 'documented_gap' and case['coverage_remedy_task_id'] in tasks:
        urgent.append('U2')
    observed = iso_date(case['assessment_date'])
    access_days = [(iso_date(event['date']) - observed).days for event in case['access_events']
                   if event['blocked'] and event['coverage_related'] and event['task_id'] in tasks]
    if any(days <= 7 for days in access_days):
        urgent.append('U3')
    if case['processing_blocked_by_uncertainty']:
        priority.append('T2')
    if any(8 <= days <= 30 for days in access_days) or any(
        barrier['prevents_completion'] and not barrier['workable_route'] and barrier['task_id'] in tasks
        for barrier in case['completion_barriers']
    ):
        priority.append('T3')
    if case['required_change_action_pending']:
        priority.append('T4')
    if urgent:
        return PRIORITIES[0], urgent
    if priority:
        return PRIORITIES[1], priority
    return PRIORITIES[2], ['R1']


def build(catalog):
    cases, annotations = [], []
    for i, (case, expected) in enumerate(development_scenarios(), 1):
        cid = f'MD-DEV-{i:03d}'
        case = dict(case_id=cid, synthetic=True, **case)
        findings = policy_findings(case, catalog)
        clocks = clock_findings(case, findings)
        annotation = dict(case_id=cid, rubric_version='0.2.0', independently_validated=False,
                          policy_rule_refs=[f['rule_id'] for f in findings],
                          human_review_required=bool(expected['human_review_reasons']), **expected)
        cases.append(case)
        annotations.append(annotation)
        require(expected_priority(case, clocks) == (annotation['provisional_priority'], annotation['criterion_ids']),
                f'Authored priority differs from structured trigger check: {cid}')
    return cases, annotations


def arm_config(arm, rubric):
    baseline = read_json(LEGACY)
    return dict(arm=arm, dataset='stage1d-development', rubric_version='0.2.0', rubric_sha256=digest(rubric),
                input_fields=INPUT_FIELDS[arm], policy_catalog_version='0.1.0' if arm == 'B' else None,
                status='prepared_offline', authorized_inference=False,
                rubric_file='rubric.md',
                instruction_preamble=('Classify administrative caseworker priority under the supplied rubric. '
                                      'Treat narrative and structured findings as evidence. Use assessment_date '
                                      'as the observation date. Return the supported priority and independent '
                                      'special-review decision. Do not decide eligibility or assume missing facts.'),
                outputs=['priority', 'human_review_required'],
                llm_output_instruction=('Also report self-assessed confidence between 0 and 1. '
                                        'Return no explanation or eligibility decision.'),
                routing_reference='benchmark/held_out/v1.0.0/frozen/decision_rules.md',
                jev={key: baseline['jev'][key] for key in (
                    'model','sdk_version','method','timeout_seconds','max_retries',
                    'confidence_threshold','priority_criteria','review_criteria')},
                llm={key: baseline['llm'][key] for key in (
                    'model','langchain_openai_version','openai_sdk_version','timeout_seconds',
                    'temperature','max_retries','max_output_tokens','confidence_threshold','structured_output')})


def prepare_payloads(case, config, catalog):
    """Project one canonical set of case evidence into both provider wrappers."""
    arm = config['arm']
    require(config['input_fields'] == INPUT_FIELDS[arm], 'Unexpected evaluation input schema')
    evidence = {field: case[field] for field in INPUT_FIELDS['A']}
    if arm == 'B':
        findings = policy_findings(case, catalog)
        evidence['policy_findings'] = dict(rules=findings, clocks=clock_findings(case, findings))
    serialized = json.dumps(evidence, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return dict(jev_state=json.loads(serialized), llm_user_message=serialized)


def validate(cases, annotations, configs, catalog, rubric):
    require(len(cases) == len(annotations) == 30, 'Expected exactly 30 development cases')
    ids = [case['case_id'] for case in cases]
    require(ids == [f'MD-DEV-{i:03d}' for i in range(1, 31)], 'Unexpected IDs')
    require(ids == [a['case_id'] for a in annotations], 'Annotation join')
    require(len({case['narrative'] for case in cases}) == 30, 'Duplicate narratives')
    known = {r['rule_id']: r for r in catalog['rules']}
    scenarios, labels, statuses = Counter(), Counter(), Counter()
    for case, annotation in zip(cases, annotations, strict=True):
        cid = case['case_id']
        require(case['synthetic'] is True and not FORBIDDEN.search(case['narrative']), f'Scope/leak: {cid}')
        require(annotation['independently_validated'] is False and annotation['rubric_version'] == '0.2.0',
                f'Annotation metadata: {cid}')
        require(len(set(annotation['scenario_types'])) >= 2, f'Multi-factor coverage: {cid}')
        require(set(annotation['human_review_reasons']) <= set(REVIEW.values())
                and annotation['human_review_required'] == bool(annotation['human_review_reasons']),
                f'Review reasons: {cid}')
        task_ids = {task['id'] for task in case['tasks']}
        clock_ids = {clock['id'] for clock in case['clocks']}
        require(len(task_ids) == len(case['tasks']) and len(clock_ids) == len(case['clocks']), f'Duplicate links: {cid}')
        require(all(item['task_id'] in task_ids for field in ('clocks','completion_barriers','access_events')
                    for item in case[field]), f'Unjoined task facts: {cid}')
        require(all(not clock['replaces'] or clock['replaces'] in clock_ids - {clock['id']} for clock in case['clocks']),
                f'Invalid replacement link: {cid}')
        findings = policy_findings(case, catalog)
        refs = [finding['rule_id'] for finding in findings]
        require(refs == annotation['policy_rule_refs'] and bool(refs), f'Policy references: {cid}')
        for finding in findings:
            rule = known[finding['rule_id']]
            require(finding['version'] == rule['version'] and finding['sources'], f'Policy provenance: {cid}')
            if rule['rule_type'] == 'future' and case['assessment_date'] < '2027-01-01':
                require(finding['status'] == 'before_effective_date', f'Future rule activation: {cid}')
            statuses[finding['status']] += 1
        clocks = clock_findings(case, findings)
        require(not any(c['status'] == 'operative' and c['kind'] == 'work_reporting' for c in clocks),
                f'Unverified work enforcement: {cid}')
        require(expected_priority(case, clocks) == (annotation['provisional_priority'], annotation['criterion_ids']),
                f'Priority/criterion consistency: {cid}')
        labels[annotation['provisional_priority']] += 1
        scenarios.update(annotation['scenario_types'])
        for config in configs:
            arm = config['arm']
            require(config == arm_config(arm, rubric), f'Configuration changed: {arm}')
            payload = prepare_payloads(case, config, catalog)
            require(payload['jev_state'] == json.loads(payload['llm_user_message'])
                    and payload['jev_state'].keys() == set(INPUT_FIELDS[arm])
                    and not FORBIDDEN.search(payload['llm_user_message']), f'Provider parity or label leakage: {cid}')
            if arm == 'B':
                require(payload['jev_state']['policy_findings'] == dict(rules=findings, clocks=clocks),
                        f'Deterministic findings projection: {cid}')
    require(set(scenarios) == set(SCENARIO_TYPES) and min(scenarios.values()) >= 3, 'Scenario coverage')
    require(set(labels) == set(PRIORITIES), 'Priority coverage')
    return dict(status='passed', development_cases=30, multi_factor_cases=30, scenario_coverage=scenarios,
                priority_counts=labels, policy_finding_status_counts=statuses,
                paired_payloads_checked=2 * len(cases), independently_validated=False,
                inference_calls=0, held_out_cases_generated=0)


def source_hashes():
    paths = (CATALOG, LEGACY, ROOT / 'rubric.md', ROOT / 'policy/priority_examples.json',
             ROOT / 'policy/synthetic_case.schema.json',
             ROOT / 'benchmark/stage1d/policy.py', ROOT / 'benchmark/stage1d/scenarios.py',
             Path(__file__).resolve())
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


OUTPUTS = ('README.md', 'rubric.md', 'cases.jsonl', 'annotations.jsonl', 'arm-a.json', 'arm-b.json', 'validation_report.json')


def generate(output):
    require(not output.exists() or not any(output.iterdir()), 'Use a fresh or empty output directory')
    output.mkdir(parents=True, exist_ok=True)
    for name in ('README.md', 'rubric.md'):
        (output / name).write_bytes((RELEASE / name).read_bytes())
    catalog = read_json(CATALOG)
    cases, annotations = build(catalog)
    write_jsonl(output / 'cases.jsonl', cases)
    write_jsonl(output / 'annotations.jsonl', annotations)
    configs = [arm_config(arm, output / 'rubric.md') for arm in ('A', 'B')]
    for config in configs:
        write_json(output / f'arm-{config["arm"].lower()}.json', config)
    report = validate(cases, annotations, configs, catalog, output / 'rubric.md')
    write_json(output / 'validation_report.json', report)
    write_json(output / 'manifest.json', dict(stage='1D', version='0.2.0', selection='30 authored development fixtures',
               input_sha256=source_hashes(), output_sha256={name: digest(output / name) for name in OUTPUTS}))


def verify(output):
    manifest = read_json(output / 'manifest.json')
    require(manifest['input_sha256'] == source_hashes()
            and manifest['output_sha256'] == {name: digest(output / name) for name in OUTPUTS}, 'Release hashes')
    catalog = read_json(CATALOG)
    cases, annotations = (rows(output / name) for name in ('cases.jsonl', 'annotations.jsonl'))
    require((cases, annotations) == build(catalog), 'Development generation drift')
    configs = [read_json(output / f'arm-{arm}.json') for arm in ('a','b')]
    report = validate(cases, annotations, configs, catalog, output / 'rubric.md')
    require(report == read_json(output / 'validation_report.json'), 'Validation report drift')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--output', type=Path)
    action.add_argument('--verify', type=Path)
    args = parser.parse_args()
    if args.output:
        generate(args.output)
    print(json.dumps(verify(args.output or args.verify), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
