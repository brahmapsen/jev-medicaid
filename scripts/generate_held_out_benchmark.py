"""Offline held-out extension of the Maryland synthetic generator."""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from scripts.generate_maryland_dataset import AS_OF, ROOT, annotate, base, digest, electronic, iso, set_due, write_csv, write_jsonl
from scripts.validate_maryland_dataset import require, rows, validate_case

RELEASE = ROOT / 'benchmark/held_out/v1.0.0'
EXPLORATORY = ROOT / 'datasets/maryland_magi_adults/v0.1.0'
VERSION = '1.0.0'
SEED = 20261121
REVIEW_SEED = 721903
FIELDS = ['case_id', 'narrative', 'assessment_date', 'reviewer_priority', 'reviewer_notes']
CLOCKS = ((-3, -1, 0, 1, 2, 3, 4, 5, 6, 7), (8, 9, 10, 12, 15, 18, 21, 24, 27, 30),
          (31, 32, 33, 34, 36, 38, 40, 42, 44, 46))
# Each entry specifies the underlying event, the concrete next action and its timing mechanism.
TEMPLATES = {
    'unsigned_renewal_attestation': (
        'The paper renewal was indexed without its signed attestation page. The agency confirms the rest of the renewal is complete.',
        'Collect the signature page through the authorized attestation channel.', 'deadline'),
    'restored_document_scan': (
        'A mailroom scanner damaged the renewal barcode. The original pages are now in a recoverable image file, with no action needed from the member.',
        'Link the recovered scan to the correct renewal in the intake queue.', 'deadline'),
    'renewal_packet_supersession': (
        'Two versions of the renewal are in the portal. A clerk confirmed that the later signed submission is controlling and marked the earlier packet superseded.',
        'Remove the superseded packet from the decision queue and route the signed replacement.', 'deadline'),
    'renewal_transfer_acceptance': (
        'The outgoing Maryland office sent the complete renewal after an in-state case transfer. The receiving office has the packet but has yet to accept ownership.',
        'Have the receiving office accept queue ownership so it can complete the renewal.', 'deadline'),
    'dispensing_identifier_crosswalk': (
        'The pharmacy can see an active record, but a second member identifier is attached to the prescription and the claim will not go through.',
        'Send the confirmed identifier crosswalk to the pharmacy for claim reprocessing.', 'medication'),
    'clinic_coverage_file_mismatch': (
        'A clinic has refused to schedule the planned service against an outdated enrollment file. Its staff confirmed the updated member record can be sent directly.',
        'Transmit the current enrollment record to the clinic and confirm it was received.', 'scheduled_care'),
    'renewal_batch_omission': (
        'A renewal was approved and a batch reconciliation found that the approval was absent from the downstream enrollment export.',
        'Reconcile the approved renewal against the enrollment export and resend the member segment.', 'gap'),
    'identity_merge_routing': (
        'Two case records with the same internal identifier were joined during a migration. The renewal decision is in the correct source record.',
        'Repair the cross-reference between the renewal decision and the enrollment record.', 'gap'),
    'representative_authority': (
        'A designated representative returned the renewal. The signed designation and renewal are on file, and their association is part of the remaining review.',
        'Confirm the designation and associate it with the renewal record.', 'barrier'),
    'signature_adapter': (
        'The renewal attestation uses a supported electronic signature device. The service desk opened a ticket to check whether the submitted signature can be read.',
        'Verify the attestation through the accessible signing channel and clear the service ticket.', 'barrier'),
}


def make_case(family, band, offset, rng, schema):
    record, facts, meta = base(rng, schema)
    event, action, mechanism = TEMPLATES[family]
    days = CLOCKS[band][offset]
    set_due(record, facts, days if mechanism in {'deadline', 'barrier'} else 35 + offset)
    electronic(record)
    v = record['verification']['items'][0]
    v.update(notice_date=None, received_date=None, electronic_checked_date=iso(-3))
    facts.update(pending_action=action, action_actor='worker', pending_since=iso(-1 - offset),
                 coverage_status_basis='The renewal record shows active coverage today.')
    if family == 'unsigned_renewal_attestation':
        facts['action_actor'] = 'beneficiary_and_worker'
    meta.update(scenario_family=family, policy_rule_refs=['MD-A01', 'MD-R02'])
    if mechanism in {'medication', 'scheduled_care'}:
        days = max(0, days)
        facts['access_events'] = [dict(kind=mechanism, date=iso(days), coverage_related=True,
                                       blocked=True, description=event)]
        field = 'medication_access' if mechanism == 'medication' else 'care_access'
        record['circumstances'][field] = f'{event} Needed on {iso(days)}.'
        meta['human_review_reasons'] = ['H05_ACCESS']
    if mechanism == 'gap':
        if band == 0:
            facts.update(coverage_status='interrupted_recorded', gap_addressable=True,
                         coverage_status_basis='The agency confirms that coverage is currently inactive because of the record mismatch. It can restore the enrollment record through the pending correction.')
        elif band == 1:
            facts['coverage_status_basis'] = 'The agency and enrollment file disagree about current coverage. The worker cannot confirm the active record until the mismatch is reconciled.'
            facts['coverage_status'] = 'unknown'
            facts['material_uncertainties'] = [facts['coverage_status_basis']]
            meta['human_review_reasons'] = ['H02_FACT_CONFLICT']
        else:
            facts['coverage_status_basis'] = 'The worker confirmed current coverage in both systems. The correction concerns an archived duplicate and will not affect current enrollment.'
    if mechanism == 'barrier':
        if band == 1:
            set_due(record, facts, 35 + offset)
            v.update(due_date=None, notice_date=None, received_date=None)
            barrier = {
                'representative_authority': 'The upload system blocks access to the signed designation. The worker cannot confirm the representative until document access is restored.',
                'signature_adapter': 'The signature viewer cannot open the submitted attestation. The worker cannot complete review without an accessible version.',
            }[family]
            facts['completion_barriers'] = [barrier]
            meta['human_review_reasons'] = ['H06_ACCOMMODATION']
        elif band == 2:
            facts['notes'].append('The service desk can retrieve the signed document, and the member needs to take no further action.')
    facts['notes'].insert(0, event)
    return record, facts, meta


def narrative(record, facts, variant):
    date = facts['active_deadline']['date']
    income = record['income']['monthly_magi_cents']
    context = (f'The record is a Maryland adult Medicaid renewal. The member reports ${income / 100:,.2f} '
               'in gross monthly wages, and the electronic wage match is compatible.')
    clock = f'The current renewal notice gives {date} as the response date.'
    if facts['access_events']:
        event = facts['access_events'][0]
        clock += f' The {event["kind"].replace("_", " ")} is needed on {event["date"]}.'
    details = ' '.join([*facts['notes'], facts['coverage_status_basis'], *facts['completion_barriers']])
    next_action = 'Next step for the worker: '
    if facts['action_actor'] == 'beneficiary_and_worker':
        next_action = 'Next step for the worker and member: '
    action = next_action + facts['pending_action']
    since = f'The task has been open since {facts["pending_since"]}.'
    layouts = ((details, clock, context, since, action), (context, details, action, clock, since),
               (action, details, since, clock, context))
    return ' '.join(layouts[variant])


def build():
    schema = json.loads((RELEASE / 'frozen/synthetic_case.schema.json').read_text())
    rng = random.Random(SEED)
    bundles = [make_case(family, band, offset, rng, schema)
               for family in TEMPLATES for band in range(3) for offset in range(10)]
    rng.shuffle(bundles)
    facts, narratives, labels = [], [], []
    for i, (record, operational, meta) in enumerate(bundles, 1):
        cid = f'MD-SYN-{10000 + i}'
        person_id = f'{cid}-P'
        record['case_id'] = cid
        record['person']['person_id'] = person_id
        record['household']['members'][0]['person_id'] = person_id
        record['income']['components'][0]['owner_person_id'] = person_id
        facts.append(dict(case_id=cid, record=record, operational_facts=operational))
        narratives.append(dict(case_id=cid, narrative=narrative(record, operational, rng.randrange(3))))
        labels.append(dict(case_id=cid, rubric_version='0.1.0', policy_catalog_version='0.1.0',
                           **annotate(record, operational, meta)))
    return facts, narratives, labels


def sample(narratives, labels):
    by_id = {row['case_id']: row['narrative'] for row in narratives}
    rng = random.Random(REVIEW_SEED)
    selected = []
    for label in ('P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE'):
        stratum = sorted(a['case_id'] for a in labels if a['provisional_priority'] == label)
        selected.extend(rng.sample(stratum, 30))
    rng.shuffle(selected)
    return [dict(case_id=cid, narrative=by_id[cid], assessment_date=AS_OF.isoformat(),
                 reviewer_priority='', reviewer_notes='') for cid in selected]


def normalized(text):
    return ' '.join(text.casefold().split())


def shingles(text, size):
    masked = re.sub(r'\$[\d,.]+|\b\d+(?:-\d+)*\b', ' number ', text.casefold())
    words = re.findall(r'\w+', masked)
    return set(zip(*(words[i:] for i in range(size))))


def overlap(previous, current, size, threshold):
    left = [(cid, shingles(text, size)) for cid, text in previous.items()]
    right = [(cid, shingles(text, size)) for cid, text in current.items()]
    peak = (0, '', '')
    flags = []
    for a, x in left:
        for b, y in right:
            score = len(x & y) / len(x | y)
            peak = max(peak, (score, a, b))
            if score >= threshold:
                flags.append([a, b])
    return dict(threshold=threshold, flagged_pairs=flags, max_similarity=round(peak[0], 6),
                closest_ids=list(peak[1:]), pairs_compared=len(left) * len(right))


def validate(output):
    schema = json.loads((output / 'frozen/synthetic_case.schema.json').read_text())
    catalog = json.loads((output / 'frozen/maryland_magi_rules.json').read_text())
    rule_versions = {(r['rule_id'], r['version']) for r in catalog['rules']}
    questions = {q['id'] for q in catalog['open_questions']}
    cases, narratives, labels = (rows(output / name) for name in ('cases.jsonl', 'narratives.jsonl', 'annotations.jsonl'))
    ids = {r['case_id'] for r in cases}
    require(len(ids) == len(cases) == len(narratives) == len(labels) == 300, 'Case count or duplicate IDs')
    for f, a, n in zip(cases, labels, narratives, strict=True):
        validate_case(f, a, n, schema, rule_versions, questions)
        operational = f['operational_facts']
        require(operational['coverage_status_basis'] in n['narrative'], 'Coverage evidence omitted')
        for event in operational['access_events']:
            require(event['date'] in n['narrative'] and event['description'] in n['narrative'], 'Access evidence omitted')
        for barrier in operational['completion_barriers']:
            require(barrier in n['narrative'], 'Completion barrier omitted')
    old_families = {r['scenario_family'] for r in rows(EXPLORATORY / 'annotations.jsonl')}
    families = Counter(a['scenario_family'] for a in labels)
    require(families == dict.fromkeys(TEMPLATES, 30) and not old_families & families.keys(), 'Template inventory')
    distribution = Counter(a['provisional_priority'] for a in labels)
    require(len(distribution) == 3 and set(distribution.values()) == {100}, 'Priority balance')
    family_priority = Counter((a['scenario_family'], a['provisional_priority']) for a in labels)
    require(len(family_priority) == 30 and set(family_priority.values()) == {10}, 'Within-template priority balance')
    old_texts = {r['case_id']: r['narrative'] for r in rows(EXPLORATORY / 'narratives.jsonl')}
    new_texts = {r['case_id']: r['narrative'] for r in narratives}
    current = set(map(normalized, new_texts.values()))
    require(len(old_texts) == 200 and not ids & old_texts.keys(), 'Exploratory inventory or ID collision')
    require(len(current) == 300 and not current & set(map(normalized, old_texts.values())), 'Exact narrative overlap')
    audits = {'masked_narrative_trigrams': overlap(old_texts, new_texts, 3, .45)}
    old_cases = rows(EXPLORATORY / 'cases.jsonl')
    old_actions = {r['case_id']: r['operational_facts']['pending_action'] for r in old_cases}
    new_actions = {r['case_id']: r['operational_facts']['pending_action'] for r in cases}
    require(not set(map(normalized, old_actions.values())) & set(map(normalized, new_actions.values())), 'Identical pending actions')
    audits['masked_pending_action_bigrams'] = overlap(old_actions, new_actions, 2, .45)
    require(not any(a['flagged_pairs'] for a in audits.values()), 'Near-duplicate overlap')
    with (output / 'human_labeling.csv').open(newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        require(reader.fieldnames == FIELDS, 'Reviewer field leak')
        review = list(reader)
    require(review == sample(narratives, labels), 'Reviewer selection, order or fields changed')
    ref = {a['case_id']: a['provisional_priority'] for a in labels}
    return dict(status='passed', cases=300, exploratory_cases=200, exact_cross_set_duplicates=0,
                template_family_overlap=0, unique_held_out_narratives=300, overlap_checks=audits,
                held_out_template_counts=families, provisional_priority_distribution=distribution,
                review_cases=len(review), review_strata=Counter(ref[r['case_id']] for r in review),
                inference_calls=0, independently_validated=False)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def inventory(directory):
    return {p.relative_to(directory).as_posix(): digest(p) for p in sorted(directory.rglob('*')) if p.is_file()}


def verify(output):
    manifest = json.loads((output / 'manifest.json').read_text())
    files = inventory(output)
    del files['manifest.json']
    require(files == manifest['output_sha256'], 'Release file inventory or hashes changed')
    for path, expected in manifest['input_sha256'].items():
        require(digest(ROOT / path) == expected, f'Frozen input changed: {path}')
    require(validate(output) == json.loads((output / 'validation_report.json').read_text()), 'Validation report changed')


def generate(output, created_at):
    require(created_at.tzinfo is not None, 'Creation timestamp requires a UTC offset')
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())), 'Output must be a new or empty directory')
    if (RELEASE / 'manifest.json').exists():
        verify(RELEASE)
    frozen = json.loads((RELEASE / 'frozen/configuration.json').read_text())
    for path, expected in frozen['frozen_input_sha256'].items():
        require(digest(ROOT / path) == expected, f'Frozen input changed: {path}')
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(RELEASE / 'frozen', output / 'frozen')
    for name in ('README.md', 'reviewer_instructions.md'):
        shutil.copyfile(RELEASE / name, output / name)
    facts, narratives, labels = build()
    for name, data in [('cases.jsonl', facts), ('narratives.jsonl', narratives), ('annotations.jsonl', labels)]:
        write_jsonl(output / name, data)
    write_csv(output / 'human_labeling.csv', FIELDS, sample(narratives, labels))
    write_json(output / 'validation_report.json', validate(output))
    sources = dict(frozen['frozen_input_sha256'])
    for archive in [EXPLORATORY, ROOT / 'evaluation']:
        sources.update({str(archive.relative_to(ROOT) / p): h for p, h in inventory(archive).items()})
    for p in ('scripts/generate_held_out_benchmark.py', 'scripts/reviewer_agreement.py'):
        sources[p] = digest(ROOT / p)
    write_json(output / 'manifest.json', dict(
        benchmark_version=VERSION, generator_version=VERSION, base_generator_version='0.1.0',
        rubric_version='0.1.0', policy_catalog_version='0.1.0', created_at=created_at.isoformat(),
        assessment_date=AS_OF.isoformat(), python=sys.version.split()[0], generation_seed=SEED, reviewer_seed=REVIEW_SEED,
        case_count=300, template_count=len(TEMPLATES), cases_per_template=30, cases_per_template_per_priority=10,
        reviewer_cases_per_priority=30, synthetic=True, inference_run=False,
        input_sha256=sources, output_sha256=inventory(output)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--output', type=Path)
    action.add_argument('--verify', type=Path)
    parser.add_argument('--created-at', type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.output:
        generate(args.output, args.created_at or datetime.now(ZoneInfo('America/New_York')).replace(microsecond=0))
    verify(args.output or args.verify)
    print((args.output or args.verify).joinpath('validation_report.json').read_text(), end='')


if __name__ == '__main__':
    main()
