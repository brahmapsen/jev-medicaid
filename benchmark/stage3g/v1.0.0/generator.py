"""Generate the fixed Stage 3G synthetic design without provider calls."""

import hashlib
import json
import random
import re
import runpy
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from benchmark.stage1d.policy import clock_findings, policy_findings
from benchmark.stage3e_safe_extractor import evidence
from scripts.generate_held_out_benchmark import normalized, overlap
from scripts.generate_stage1d_development import expected_priority
from scripts.generate_stage1e_benchmark import historical, rationale, rows
from scripts.run_stage3d import audit, FROZEN, STAGE3C

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
ORIGINAL = OUT.parents[1] / 'stage3d/v1.0.0'
SEED = 2026120603
VERSION = '1.0.0'

# Each row corresponds to a Stage 3D mechanism in design order. Each pair
# describes alternate administrative work for a new family, within that slot.
SCENARIOS = {
    'payroll_token_crosswalk': ('Resolve payroll token aliases for the renewal', 'Validate an alternate payee key for the renewal'),
    'overtime_ledger_adjustment': ('Correct the overtime ledger for the renewal', 'Resolve the premium-hours entry for the renewal'),
    'custody_schedule_attachment': ('Reconcile custody calendars for the renewal', 'Compare parental-care schedules for the renewal'),
    'care_arrangement_affidavit': ('Attach the care arrangement affidavit to the renewal', 'Index the sponsor declaration for the renewal'),
    'apprentice_hours_certificate': ('Incorporate the apprentice-hours certificate into the application', 'Validate the apprenticeship roster for the application'),
    'piecework_period_adjustment': ('Correct the piecework earnings interval for the renewal', 'Resolve the production bonus period for the renewal'),
    'federal_service_record_conflict': ('Reconcile service-history extracts for the renewal', 'Compare the civil-service records for the renewal'),
    'vocational_roll_reconciliation': ('Resolve the workshop roster entry for the renewal', 'Index the vocational attendance receipt for the renewal'),
    'school_pickup_signature_access': ('Arrange remote signing before school pickup for the renewal', 'Organize a substitute signature session for the renewal'),
    'respite_shift_submission_access': ('Arrange evening intake for the renewal', 'Coordinate a courier pickup for the renewal'),
    'building_access_correspondence': ('Correct the building entry address for the renewal', 'Update the delivery access code for the renewal'),
    'mobile_office_access_barrier': ('Arrange a staffed kiosk visit for the renewal', 'Coordinate bookmobile intake for the renewal'),
    'dose_pack_transfer': ('Reconcile the dose-pack transfer for the renewal', 'Correct the dispensing authorization for the renewal'),
    'compound_supplier_coverage': ('Repair the compounding supplier enrollment for the renewal', 'Restore the distributor billing link for the renewal'),
    'digital_consent_separate_attachment': ('Register the digital consent for the renewal', 'Reconcile the consent barcode for the renewal'),
    'application_intake_receipt_gap': ('Trace the timestamped intake voucher for the application', 'Reconcile the reception ledger for the application'),
}
BARRIERS = {
    'school_pickup_signature_access': ('A school pickup change prevents attendance', 'A canceled after-school session prevents attendance'),
    'respite_shift_submission_access': ('The respite shift overlaps intake', 'The relief aide is available only after the intake desk closes'),
    'mobile_office_access_barrier': ('A detour prevents reaching the mobile office', 'A lift outage prevents access to the submission counter'),
}
CHANNELS = ('the scanned file', 'the intake log', 'the service desk record', 'the worker worksheet')


def shifted(value, days):
    return (date.fromisoformat(value) + timedelta(days=days)).isoformat()


def spell(value, long_dates):
    return date.fromisoformat(value).strftime('%B %d, %Y').replace(' 0', ' ') if long_dates else value


def render(case):
    family = case['family']
    source = case['record_channel']
    task = case['tasks'][0]['description']
    clauses = [f'The worker reviewed {source} on {case["assessment_date"]}'
               + (' and confirmed active coverage.' if case['coverage_status'] == 'active' else '.')]
    clocks = case['clocks']
    main = next((clock for clock in clocks if clock['id'] == 'main'), None)
    if main is None:
        clauses.append('The underlying earnings adjustment was completed, with indexing still pending.')
    elif not main['date']:
        clauses.append('The signed receipt date is missing; the unresolved intake discrepancy blocks the application decision.')
    else:
        day = spell(main['date'], case['long_clock_dates'])
        if case['workflow'] == 'application':
            received = case['signed_receipt']
            if main.get('replaces'):
                old = spell(clocks[0]['date'], case['long_clock_dates'])
                clauses.append(f'After the designee received a signed application on {received}, the agency approved an application processing extension from {old} to {day}.')
            else:
                clauses.append(f'The designee received a signed application on {received}; the agency recorded {day} as the pending decision target.')
        else:
            clauses.append({
                'agency': f'An agency notice gives the remaining renewal response a due date: {day}.',
                'action_date': f'For the active renewal response, the current action date is {day}.',
                'by_date': f'The renewal response must be completed by {day} under the latest agency notice.',
            }[case['style']])
    if family == 'digital_consent_separate_attachment':
        old, new = (spell(clock['date'], case['long_clock_dates']) for clock in clocks[-2:])
        clauses.append(f'An approved proof response deadline was extended from {old} to {new}.')
    status = case['coverage_status']
    if status == 'interrupted':
        clauses.append('The billing record confirms current coverage is interrupted; the pending correction can address it.')
    if case['processing_blocked_by_uncertainty'] and main and main['date']:
        topic = 'the plan enrollment record' if status == 'conflicting reports' else 'the supporting records'
        clauses.append(f'Two entries in {topic} conflict and prevent completion of the open action.')
    if case['income_or_household_change']:
        clauses.append('The agency received the update, but the required correction is outstanding.' if case['required_change_action_pending']
                       else 'The agency has already entered the update.')
    if family in BARRIERS:
        clauses.append(BARRIERS[family][case['circumstance']] +
                       ('; no workable submission channel is available.' if case['barrier_open']
                        else '; the alternate intake route is available and works.'))
    if case['access_events']:
        event = case['access_events'][0]
        outcome = 'unresolved coverage prevents delivery' if event['blocked'] else 'the dispensing team can fill it under active coverage'
        clauses.append(f'The dose pack is scheduled for {event["date"]}; {outcome}.')
    if case['benefit_exception_question']:
        clauses.append('A future work-reporting inquiry remains separate from this task, with no verified current obligation.')
    clauses.append(f'A contact entry is dated {case["contact_log_date"]}.')
    marker = {'agency': 'Required action: ', 'action_date': 'Pending action: ',
              'by_date': 'The worker still needs to '}[case['style']]
    clauses.append(marker + (task[0].lower() + task[1:] if case['style'] == 'by_date' else task) + '.')
    while len(clauses) > (5 if case['style'] == 'agency' else 6):
        earlier, later = clauses[-3:-1]
        clauses[-3:-1] = [earlier.removesuffix('.') + '; ' + later[0].lower() + later[1:]]
    return ' '.join(clauses)


def generate(catalog, original):
    rng = random.Random(SEED)
    families = dict(zip(original['FAMILIES'], SCENARIOS, strict=True))
    styles = ('agency', 'action_date', 'by_date')
    groups = [(list(families)[i % len(families)], (0, 1, 2), styles[i % 3]) for i in range(66)]
    groups.extend([('refill_suspension_reversed_claim', (0,), 'by_date'),
                   ('unit_number_mail_return', (2,), 'action_date')])
    entries = []
    for index, (source_family, bands, style) in enumerate(groups):
        family = families[source_family]
        offset = rng.randint(-2, 2)
        proof_offset = rng.randint(-3, 3)
        channel = rng.choice(CHANNELS)
        circumstance = rng.randrange(2)
        long_dates = rng.choice((False, True))
        action = rng.choice(SCENARIOS[family])
        # Disjoint contact-date windows keep matched groups distinct without
        # changing the frozen policy assessment date.
        contact = shifted(original['DATE'], -5 - index * 3 - rng.randrange(3))
        contrast = f'g-contrast-{index + 1:03}' if len(bands) == 3 else None
        for band in bands:
            case = original['components'](source_family, band, index, contrast, style)
            case.update(family=family, contact_log_date=contact, record_channel=channel,
                        circumstance=circumstance, long_clock_dates=long_dates, synthetic=True)
            case['tasks'][0]['description'] = (
                'Index the adjusted overtime record for the renewal'
                if source_family == 'signed_wage_correction_slip' and band == 2 else action)
            if len(case['tasks']) > 1 and case['tasks'][1]['state'] == 'completed':
                case['tasks'][1]['description'] = action
            if case['signed_receipt']:
                case['signed_receipt'] = shifted(case['signed_receipt'], offset)
            for clock in case['clocks']:
                if clock['date']:
                    delta = proof_offset if clock['kind'] == 'proof_response' else offset
                    clock['date'] = shifted(clock['date'], delta)
            for access in case['access_events']:
                access['date'] = shifted(access['date'], offset)
            findings = policy_findings(case, catalog)
            clocks = clock_findings(case, findings)
            reference = dict(case, coverage_status='documented_gap' if case['coverage_status'] == 'interrupted'
                             else 'no_gap_established')
            label, criteria = expected_priority(reference, clocks)
            case.update(
                narrative=render(case), reference_priority=label, criterion_ids=criteria,
                days_remaining=min((c['calendar_days'] for c in clocks if c['status'] == 'operative'), default=None),
                reference_rationale=rationale(case, criteria, clocks),
                policy_references=[{key: finding[key] for key in ('rule_id', 'version', 'effective_date', 'status')}
                                   for finding in findings],
            )
            entries.append(case)
    rng.shuffle(entries)
    return [dict(case, case_id=f'MD-G-{i:04}') for i, case in enumerate(entries, 1)]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validation(cases, baseline, catalog, original):
    historical_text, historical_actions, historical_families, counts = historical()
    for stage, path in (
        ('stage1e', ROOT / 'benchmark/stage1e/v1.0.0/cases.jsonl'),
        ('stage3c', STAGE3C / 'validation_cases.jsonl'),
        ('stage3d', ORIGINAL / 'cases.jsonl'),
    ):
        prior = rows(path)
        counts[stage] = len(prior)
        historical_text.update({f'{stage}/{c["case_id"]}': c['narrative'] for c in prior})
        historical_actions.update({f'{stage}/{c["case_id"]}': c['tasks'][0]['description'] for c in prior})
        historical_families.update(c.get('family', c.get('scenario_template')) for c in prior)
    # Stage 3E reuses Stage 3D, and the original retrospective reuses Stage 1C.
    fresh_text = {c['case_id']: c['narrative'] for c in cases}
    fresh_actions = {c['case_id']: c['tasks'][0]['description'] for c in cases}
    assert len(cases) == len(fresh_text) == len(set(map(normalized, fresh_text.values()))) == 200
    assert not set(fresh_text) & {key.split('/', 1)[1] for key in historical_text}
    assert not set(map(normalized, fresh_text.values())) & set(map(normalized, historical_text.values()))
    assert not set(map(normalized, fresh_actions.values())) & set(map(normalized, historical_actions.values()))
    assert not set(SCENARIOS) & historical_families
    narrative = overlap(historical_text, fresh_text, 3, .45)
    action = overlap(historical_actions, fresh_actions, 2, .45)
    assert not narrative['flagged_pairs'], narrative
    assert not action['flagged_pairs'], action

    groups = {}
    styles = Counter()
    for new in cases:
        assert set(baseline[0]) <= set(new)
        assert isinstance(new['clocks'], list) and isinstance(new['tasks'], list) and new['synthetic'] is True
        assert new['assessment_date'] == catalog['researched_on']
        assert new['workflow'] in ('renewal', 'application')
        assert not re.search(r'\b(?:P[123]_[A-Z]+|[UTR][1-4])\b|reference_priority|reference_rationale|contrast_id',
                             new['narrative'])
        assert 3 <= len(re.split(r'(?<=[.!?])\s+', new['narrative'])) <= 6
        assert new['tasks'][0]['state'] == 'pending' and new['tasks'][0]['description'].casefold() in new['narrative'].casefold()
        assert all(c['date'] is None or any(spell(c['date'], fmt) in new['narrative'] for fmt in (False, True))
                   for c in new['clocks'])
        assert all(a['date'] in new['narrative'] and (('prevents delivery' in new['narrative']) == a['blocked'])
                   for a in new['access_events'])
        assert not new['completion_barriers'] or ('no workable submission channel' in new['narrative']) == new['barrier_open']
        assert ('current coverage is interrupted' in new['narrative']) == (new['coverage_status'] == 'interrupted')
        findings = policy_findings(new, catalog)
        assert all(f['status'] in ('historical_reference', 'before_effective_date', 'dated_policy_in_scope') for f in findings)
        assert new['policy_references'] == [{key: f[key] for key in ('rule_id', 'version', 'effective_date', 'status')}
                                            for f in findings]
        clocks = clock_findings(new, findings)
        ref = dict(new, coverage_status='documented_gap' if new['coverage_status'] == 'interrupted' else 'no_gap_established')
        assert expected_priority(ref, clocks) == (new['reference_priority'], new['criterion_ids'])
        assert new['days_remaining'] == min((c['calendar_days'] for c in clocks if c['status'] == 'operative'), default=None)
        payload = evidence(new['narrative'], new['assessment_date'], catalog)
        assert set(payload) == {'narrative', 'assessment_date', 'extracted_facts', 'policy_findings'}
        assert not re.search(r'\b(?:P[123]_[A-Z]+|[UTR][1-4])\b|reference_priority|reference_rationale|contrast_id|MD-G-',
                             json.dumps(payload))
        if new['contrast_id']:
            groups.setdefault(new['contrast_id'], []).append(new)
        styles[(new['style'], new['reference_priority'])] += 1
    assert len(groups) == 66
    for group in groups.values():
        assert len(group) == 3 and {c['reference_priority'] for c in group} == {'P1_URGENT','P2_PRIORITY','P3_ROUTINE'}
        assert len({(c['family'], c['style'], c['contact_log_date']) for c in group}) == 1
    distributions = {}
    for key in ('reference_priority', 'workflow', 'style', 'assessment_date'):
        distributions[key] = Counter(c[key] for c in cases)
        assert distributions[key] == Counter(c[key] for c in baseline)
    distributions['scenario_tags'] = Counter(tag for c in cases for tag in c['scenario_types'])
    assert distributions['scenario_tags'] == Counter(tag for c in baseline for tag in c['scenario_types'])
    assert styles == Counter((c['style'], c['reference_priority']) for c in baseline)
    return dict(prior_corpora=counts, narrative_overlap=narrative, action_overlap=action, **distributions)


def write_manifest(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write('\n')


def main():
    pipeline = OUT / 'frozen_pipeline_manifest.json'
    frozen = json.loads(pipeline.read_text())
    for path, expected in frozen['sha256'].items():
        if digest(ROOT / path) != expected:
            raise ValueError(f'Frozen pipeline file changed: {path}')
    if any((OUT / name).exists() for name in ('cases.jsonl', 'manifest.json', 'generation_failure.json')):
        raise FileExistsError('An attempt already exists. Preserve it for review.')
    generated_at = datetime.now(ZoneInfo('America/New_York')).isoformat(timespec='seconds')
    original = runpy.run_path(str(ORIGINAL / 'generator.py'))
    catalog = json.loads((FROZEN / 'maryland_magi_rules.json').read_text())
    cases = generate(catalog, original)
    with (OUT / 'cases.jsonl').open('x', encoding='utf-8') as stream:
        for case in cases:
            stream.write(json.dumps(case, sort_keys=True, ensure_ascii=False) + '\n')
    metadata = dict(
        seed=SEED, generator_version=VERSION, generated_at=generated_at, case_count=len(cases),
        generator_sha256=digest(Path(__file__)), dataset_sha256=digest(OUT / 'cases.jsonl'),
        pipeline_freeze_manifest=pipeline.name, pipeline_freeze_sha256=digest(pipeline),
        reference_label_provenance='Python rules using the frozen v0.2.0 rubric and structured synthetic facts',
        command='python -B benchmark/stage3g/v1.0.0/generator.py',
    )
    try:
        metadata['validation'] = validation(cases, rows(ORIGINAL / 'cases.jsonl'), catalog, original)
    except Exception as exc:
        write_manifest(OUT / 'generation_failure.json', dict(metadata, validation_status='failed', error=str(exc)))
        raise
    write_manifest(OUT / 'manifest.json', dict(metadata, validation_status='passed'))


if __name__ == '__main__':
    main()
