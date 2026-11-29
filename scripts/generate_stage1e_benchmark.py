"""Freeze, generate and verify the Stage 1E benchmark without any provider calls."""
import argparse
import csv
import json
import random
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from benchmark.stage1d.policy import clock_findings, policy_findings
from benchmark.stage1d.scenarios import PRIORITIES, SCENARIO_TYPES
from benchmark.stage1e.scenarios import TEMPLATES, make_example
from scripts.generate_held_out_benchmark import inventory, normalized, overlap
from scripts.generate_maryland_dataset import ROOT, digest, write_csv, write_jsonl
from scripts.generate_stage1d_development import (
    FORBIDDEN, expected_priority, prepare_payloads, read_json, write_json,
)
from scripts.validate_maryland_dataset import require, rows

VERSION = '1.0.0'
GENERATOR_VERSION = '0.3.0'
RELEASE = ROOT / 'benchmark/stage1e/v1.0.0'
STAGE1D = ROOT / 'benchmark/stage1d/v0.2.0'
LEGACY = ROOT / 'benchmark/held_out/v1.0.0'
EXPLORATORY = ROOT / 'datasets/maryland_magi_adults/v0.1.0'
SEED = 2026112201
REVIEW_SEED = 2026112202
FIELDS = ('case_id', 'narrative', 'assessment_date', 'reviewer_label', 'reviewer_rationale', 'uncertainty_flag')
LEAK = re.compile(r'\b(?:MD-[A-Z]\d{2}|Q\d{2})\b|provisional_priority|scenario_template', re.I)
CRITERIA = {
    'U2': 'The current documented coverage gap has a pending corrective action.',
    'T2': 'Material uncertainty blocks reliable completion.',
    'T4': 'A supported report or record correction remains unfinished.',
    'R1': 'The remaining task is ordinary and there is no supported urgent or priority trigger.',
}


def rationale(case, criteria, clocks):
    result = []
    for code in criteria:
        if code in {'U1', 'T1'}:
            operative = min((c for c in clocks if c['status'] == 'operative'), key=lambda c: c['calendar_days'])
            result.append(f"The earliest supported operative date is {operative['date']} "
                          f"({operative['calendar_days']} calendar days from assessment).")
        elif code in {'U3', 'T3'} and case['access_events']:
            result.append(f"Coverage blocks a service dated {case['access_events'][0]['date']}, with a pending remedy.")
        elif code == 'T3':
            result.append('A current barrier prevents the pending task and no workable route resolves it.')
        else:
            result.append(CRITERIA[code])
    return ' '.join(result)


def build(catalog):
    rng = random.Random(SEED)
    bundles = []
    for band in range(3):
        extra = set(rng.sample(sorted(TEMPLATES), 4))
        for template in TEMPLATES:
            for slot in range(4 + (template in extra)):
                bundles.append(make_example(template, band, slot, rng))
    rng.shuffle(bundles)
    cases, annotations = [], []
    for i, (case, annotation) in enumerate(bundles, 1):
        cid = f'MD-PUB-{i:04d}'
        case = dict(case_id=cid, synthetic=True, **case)
        findings = policy_findings(case, catalog)
        clocks = clock_findings(case, findings)
        actual = expected_priority(case, clocks)
        require(actual == (annotation['provisional_priority'], annotation['criterion_ids']), f'Rubric disagreement: {cid}')
        cases.append(case)
        annotations.append(dict(case_id=cid, rubric_version='0.2.0', policy_catalog_version='0.1.0',
                                independently_validated=False, policy_rule_refs=[
                                    dict(rule_id=f['rule_id'], version=f['version'], status=f['status']) for f in findings],
                                human_review_required=bool(annotation['human_review_reasons']),
                                rationale=rationale(case, actual[1], clocks), **annotation))
    return cases, annotations


def review_sample(cases, annotations):
    by_id = {c['case_id']: c for c in cases}
    strata = defaultdict(list)
    for annotation in annotations:
        strata[annotation['provisional_priority'], annotation['primary_scenario']].append(annotation['case_id'])
    rng = random.Random(REVIEW_SEED)
    selected = []
    for priority in PRIORITIES:
        extra = set(rng.sample(sorted(SCENARIO_TYPES), 6))
        for scenario in sorted(SCENARIO_TYPES):
            selected.extend(rng.sample(sorted(strata[priority, scenario]), 3 + (scenario in extra)))
    rng.shuffle(selected)
    return [dict(case_id=cid, narrative=by_id[cid]['narrative'], assessment_date=by_id[cid]['assessment_date'],
                 reviewer_label='', reviewer_rationale='', uncertainty_flag='') for cid in selected]


def historical():
    stage1b = ROOT / 'policy/priority_examples.json'
    audit = ROOT / 'docs/priority-stage1d-audit.md'
    texts = {}
    actions = {}
    families = set()
    counts = {}
    for name, path in (('stage1c_exploratory', EXPLORATORY), ('previous_holdout', LEGACY), ('stage1d', STAGE1D)):
        inputs = rows(path / ('cases.jsonl' if name == 'stage1d' else 'narratives.jsonl'))
        texts.update({f'{name}/{r["case_id"]}': r['narrative'] for r in inputs})
        counts[name] = len(inputs)
        for record in (inputs if name == 'stage1d' else rows(path / 'cases.jsonl')):
            action = (record['tasks'][0]['description'] if name == 'stage1d'
                      else record['operational_facts']['pending_action'])
            actions[f'{name}/{record["case_id"]}'] = action
        for r in rows(path / 'annotations.jsonl'):
            families.update(r.get(key) for key in ('scenario_family', 'scenario_template') if r.get(key))
    examples = read_json(stage1b)['examples']
    texts.update({f'stage1b/{r["case_id"]}': r['narrative'] for r in examples})
    audit_cases = re.findall(r'^\| (1D-\d{2}) ·[^|]+\| ([^|]+)\|', audit.read_text(), re.M)
    require(len(examples) == len(audit_cases) == 15, 'Prior rubric or audit example inventory')
    texts.update({f'audit/{cid}': narrative.strip() for cid, narrative in audit_cases})
    counts.update(stage1b=len(examples), stage1d_audit=len(audit_cases))
    require(len(texts) == sum(counts.values()) == 560, 'Earlier case inventory')
    return texts, actions, families, counts


def audit_overlap(cases, annotations):
    old, actions, families, counts = historical()
    new = {c['case_id']: c['narrative'] for c in cases}
    new_actions = {c['case_id']: c['tasks'][0]['description'] for c in cases}
    norm = set(map(normalized, new.values()))
    require(len(norm) == 300 and not norm & set(map(normalized, old.values())), 'Exact duplicate narrative')
    require(not set(map(normalized, actions.values())) & set(map(normalized, new_actions.values())),
            'Identical earlier action')
    require(not {a['scenario_template'] for a in annotations} & families, 'Earlier scenario family reused')
    narrative = overlap(old, new, 3, .45)
    signature = overlap(actions, new_actions, 2, .45)
    require(not narrative['flagged_pairs'] and not signature['flagged_pairs'], 'Near-duplicate overlap')
    episodes = {c['case_id']: c['administrative_context']['episode'] for c in cases}
    episode = overlap(old, episodes, 3, .45)
    require(not episode['flagged_pairs'], 'Near-duplicate scenario episode')
    return dict(earlier_case_counts=counts, exact_duplicates_within=0, exact_cross_set_duplicates=0,
                reused_family_ids=0, normalized_narrative_trigrams=narrative,
                normalized_action_bigrams=signature, normalized_episode_trigrams=episode)


def freeze(output):
    frozen = output / 'frozen'
    frozen.mkdir()
    for source, target in (
        (STAGE1D / 'rubric.md', 'rubric.md'),
        (ROOT / 'policy/maryland_magi_rules.json', 'maryland_magi_rules.json'),
    ):
        shutil.copyfile(source, frozen / target)
    previous_routing = (LEGACY / 'frozen/decision_rules.md').read_text(encoding='utf-8')
    routing_decisions = previous_routing[previous_routing.index('Both benchmark classifiers'):].split(
        '\n\nThe prompt text files', 1)[0]
    routing_decisions = routing_decisions.replace('The source hashes in configuration.json identify the exact implementation.',
                                                 'The release manifest pins the classifier source for routing.')
    (frozen / 'decision_rules.md').write_text(
        '# Frozen Stage 1E routing rules\n\n'
        'Apply rubric 0.2.0 as of each case’s assessment date. Use the exact provider prompts and '
        'request schema in the selected arm configuration. Record the model identifiers returned by the '
        'providers if a future execution is approved.\n\n' + routing_decisions + '\n',
        encoding='utf-8',
    )
    catalog = read_json(frozen / 'maryland_magi_rules.json')
    write_json(frozen / 'open_questions.json', dict(catalog_version=catalog['catalog_version'],
                 questions=catalog['open_questions'], work_enforcement='unresolved_case_level_implementation'))
    for arm in ('a', 'b'):
        config = read_json(STAGE1D / f'arm-{arm}.json')
        common = config['instruction_preamble'] + '\n\n' + (frozen / 'rubric.md').read_text(encoding='utf-8')
        prompts = {
            'jev_priority': common,
            'jev_review': common + '\nApply the Human-review criteria independently of priority. Use only the supplied case evidence.',
            'llm_system': common + '\n' + config['llm_output_instruction'],
        }
        prompt_hashes = {}
        for name, content in prompts.items():
            path = frozen / f'arm-{arm}-{name}.txt'
            path.write_bytes(content.encode('utf-8'))
            prompt_hashes[path.name] = digest(path)
        config.update(dataset='stage1e-publication-holdout', release_version=VERSION, generator_version=GENERATOR_VERSION,
                      routing_reference='decision_rules.md', prompt_sha256=prompt_hashes,
                      llm_user_message='Canonical JSON of the arm input fields. Sort keys, use UTF-8, preserve Unicode, forbid NaN.')
        write_json(frozen / f'arm-{arm}.json', config)


def validation(output):
    frozen = output / 'frozen'
    catalog = read_json(frozen / 'maryland_magi_rules.json')
    cases, labels, narratives = (rows(output / name) for name in ('cases.jsonl', 'annotations.jsonl', 'narratives.jsonl'))
    ids = [c['case_id'] for c in cases]
    require(ids == [f'MD-PUB-{i:04d}' for i in range(1, 301)] and ids == [a['case_id'] for a in labels], 'Case/label ID join')
    require(narratives == [{k: c[k] for k in ('case_id', 'narrative', 'assessment_date')} for c in cases], 'Narrative projection')
    require((cases, labels) == build(catalog), 'Seeded generation or annotations differ')
    configs = [read_json(frozen / f'arm-{arm}.json') for arm in ('a', 'b')]
    for config in configs:
        require(config['authorized_inference'] is False and config['rubric_sha256'] == digest(frozen / 'rubric.md'),
                'Frozen arm policy')
        for name, expected in config['prompt_sha256'].items():
            require(digest(frozen / name) == expected, 'Frozen prompt hash')
    priorities, scenarios, primary, cohort, status_counts = Counter(), Counter(), Counter(), Counter(), Counter()
    workflows = Counter()
    for case, annotation in zip(cases, labels, strict=True):
        require(not FORBIDDEN.search(case['narrative']) and not LEAK.search(case['narrative']), 'Narrative label leak')
        require(len(set(annotation['scenario_types'])) >= 2 and annotation['rationale'], 'Multi-factor case or rationale missing')
        task_ids = {task['id'] for task in case['tasks']}
        require(len(task_ids) == len(case['tasks']) and any(t['state'] == 'pending' for t in case['tasks']),
                'Missing or duplicate task facts')
        require(all(item['task_id'] in task_ids for key in ('clocks', 'access_events', 'completion_barriers')
                    for item in case[key]), 'Disconnected evidence')
        for item in (*case['clocks'], *case['access_events']):
            require(item['date'] is None or item['date'] in case['narrative'], 'Date omitted from narrative')
        findings = policy_findings(case, catalog)
        clocks = clock_findings(case, findings)
        for finding in findings:
            if finding['rule_id'] == 'MD-F02':
                require(finding['status'] in {'before_effective_date', 'maryland_transition_unresolved'}, 'Unverified work policy activated')
        require(expected_priority(case, clocks) == (annotation['provisional_priority'], annotation['criterion_ids']),
                'Rubric inconsistency')
        for config in configs:
            payload = prepare_payloads(case, config, catalog)
            require(payload['jev_state'] == json.loads(payload['llm_user_message'])
                    and set(payload['jev_state']) == set(config['input_fields'])
                    and not FORBIDDEN.search(payload['llm_user_message']), 'Arm provider parity or label leakage')
        priorities[annotation['provisional_priority']] += 1
        scenarios.update(annotation['scenario_types'])
        primary[annotation['primary_scenario']] += 1
        cohort[case['assessment_date']] += 1
        workflows[case['administrative_context']['workflow']] += 1
        status_counts.update(f['status'] for f in findings)
    require(set(workflows) == {'application', 'renewal'}, 'Application/renewal coverage')
    require(priorities == dict.fromkeys(PRIORITIES, 100) and scenarios.keys() == set(SCENARIO_TYPES), 'Dataset coverage')
    selected = review_sample(cases, labels)
    with (output / 'human_labeling.csv').open(newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        require(tuple(reader.fieldnames) == FIELDS and list(reader) == selected, 'Blinded worksheet drift or leakage')
    sampled = {row['case_id'] for row in selected}
    require(len(sampled) == 90, 'Duplicate review IDs')
    strata = defaultdict(Counter)
    for a in labels:
        if a['case_id'] in sampled:
            strata[a['provisional_priority']][a['primary_scenario']] += 1
    require(all(sum(c.values()) == 30 and c.keys() == set(SCENARIO_TYPES)
                and set(c.values()) <= {3,4} for c in strata.values()), 'Cross-stratification')
    return dict(status='passed', cases=300, provisional_priorities=priorities, scenario_coverage=scenarios,
                primary_scenario_coverage=primary, scenario_templates=len(TEMPLATES), assessment_date_counts=cohort, workflows=workflows,
                policy_finding_counts=status_counts, human_labeling_cases=90, private_review_strata=strata,
                provider_payload_pairs_checked=600, inference_calls=0, duplicate_audit=audit_overlap(cases, labels))


def inputs():
    paths = [
        'scripts/generate_stage1e_benchmark.py', 'scripts/stage1e_agreement.py', 'benchmark/stage1e/scenarios.py',
        'benchmark/stage1d/policy.py', 'benchmark/stage1d/scenarios.py', 'scripts/generate_stage1d_development.py',
        'scripts/generate_held_out_benchmark.py', 'scripts/generate_maryland_dataset.py',
        'scripts/validate_maryland_dataset.py', 'policy/priority_examples.json', 'policy/maryland_magi_rules.json',
        'docs/priority-stage1d-audit.md', 'uv.lock', 'rubric.md',
        'app/services/priority_classifier.py', 'app/services/llm_priority_classifier.py',
        'app/schemas/priority_prediction.py', 'app/core/config.py',
    ]
    hashes = {name: digest(ROOT / name) for name in paths}
    for directory in (EXPLORATORY, LEGACY, STAGE1D, ROOT / 'evaluation'):
        prefix = directory.relative_to(ROOT)
        hashes.update({(prefix / name).as_posix(): value for name, value in inventory(directory).items()})
    return hashes


def generate(output, created_at):
    require(created_at.utcoffset() is not None, 'Use a timestamp with an explicit UTC offset')
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())), 'Use a new or empty directory')
    output.mkdir(parents=True, exist_ok=True)
    for name in ('README.md', 'reviewer_instructions.md'):
        shutil.copyfile(RELEASE / name, output / name)
    if (RELEASE / 'manifest.json').exists():
        require(inputs() == read_json(RELEASE / 'manifest.json')['input_sha256'], 'Canonical release input changed')
        shutil.copytree(RELEASE / 'frozen', output / 'frozen')
    else:
        freeze(output)
    catalog = read_json(output / 'frozen/maryland_magi_rules.json')
    cases, labels = build(catalog)
    write_jsonl(output / 'cases.jsonl', cases)
    write_jsonl(output / 'annotations.jsonl', labels)
    write_jsonl(output / 'narratives.jsonl',
                [{k: c[k] for k in ('case_id', 'narrative', 'assessment_date')} for c in cases])
    write_csv(output / 'human_labeling.csv', FIELDS, review_sample(cases, labels))
    write_json(output / 'validation_report.json', validation(output))
    write_json(output / 'manifest.json', dict(benchmark_version=VERSION, generator_version=GENERATOR_VERSION, frozen_at=created_at.isoformat(),
               rubric_version='0.2.0', policy_catalog_version=catalog['catalog_version'],
               generation_seed=SEED, review_seed=REVIEW_SEED, created_at=created_at.isoformat(),
               python=sys.version.split()[0], evaluation_authorized=False,
               input_sha256=inputs(), output_sha256=inventory(output)))


def verify(output):
    manifest = read_json(output / 'manifest.json')
    actual = inventory(output)
    del actual['manifest.json']
    require(manifest['input_sha256'] == inputs() and manifest['output_sha256'] == actual, 'Release hash inventory differs')
    report = validation(output)
    require(report == read_json(output / 'validation_report.json'), 'Validation report differs')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--output', type=Path)
    action.add_argument('--verify', type=Path)
    parser.add_argument('--created-at', type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.output:
        generate(args.output, args.created_at or datetime.now(ZoneInfo('America/New_York')).replace(microsecond=0))
        report = read_json(args.output / 'validation_report.json')
    else:
        report = verify(args.verify)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
