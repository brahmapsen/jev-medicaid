from copy import deepcopy

from benchmark.stage1d.policy import ADULT, clock_findings, policy_findings
from benchmark.stage1d.scenarios import clock, development_scenarios
from scripts.generate_stage1d_development import CATALOG, RELEASE, arm_config, generate, prepare_payloads, read_json, verify


def status(catalog, rule, topics, assessment_date, **events):
    context = dict(jurisdiction='MD', coverage_group=ADULT, topics=topics) | events
    case = dict(assessment_date=assessment_date, policy_context=context)
    return next(item['status'] for item in policy_findings(case, catalog) if item['rule_id'] == rule)


def test_stage1d_reproduces_all_release_files(tmp_path):
    report = verify(RELEASE)
    generate(tmp_path)
    assert verify(tmp_path) == report
    published = {path.name: path.read_bytes() for path in RELEASE.iterdir() if path.is_file()}
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == published


def test_work_transition_remains_unresolved_at_and_after_announced_boundary():
    catalog = read_json(CATALOG)
    for day in ('2026-12-31', '2027-01-01', '2027-06-30', '2027-07-01'):
        actual = status(catalog, 'MD-F02', ['work_request'], day, work_determination_on=day)
        assert actual == ('before_effective_date' if day < '2027-01-01' else 'maryland_transition_unresolved')
    assert status(catalog, 'MD-F02', ['work_request'], '2027-07-01') == 'unknown_trigger_date'
    assert status(catalog, 'MD-F02', ['work_request'], '2027-07-01',
                  coverage_group=None) == 'unknown_coverage_group'


def test_retroactivity_uses_verified_filing_and_enrollment_facts():
    catalog = read_json(CATALOG)
    topics = ['retroactive_request']
    assert status(catalog, 'MD-F03', topics, '2027-01-08', application_filed_on='2026-12-31',
                  adult_group_enrollment_verified=True) == 'before_effective_date'
    assert status(catalog, 'MD-F03', topics, '2027-01-08',
                  application_filed_on='2027-01-01') == 'adult_group_enrollment_unverified'
    assert status(catalog, 'MD-F03', topics, '2027-01-08', application_filed_on='2027-01-01',
                  adult_group_enrollment_verified=True) == 'federal_scope_confirmed'


def test_deadline_supersession_preserves_independent_clock():
    case, _ = development_scenarios()[19]
    case = deepcopy(case)
    case['clocks'].append(clock('wrong_kind', 'renewal_response', '2026-12-30', 'Unrelated notice', replaces='proof'))
    result = {item['clock_id']: item for item in clock_findings(case, [])}
    assert result['proof']['status'] == 'replaced'
    assert result['proof_extension']['status'] == 'operative'
    assert result['renewal']['calendar_days'] == 8
    assert result['wrong_kind']['status'] == 'clock_unresolved'


def test_arm_b_ignores_annotations_even_if_present_on_case():
    case, annotation = development_scenarios()[0]
    catalog = read_json(CATALOG)
    config = arm_config('B', RELEASE / 'rubric.md')
    assert prepare_payloads(case, config, catalog) == prepare_payloads(case | annotation, config, catalog)
