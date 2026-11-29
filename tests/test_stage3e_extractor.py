import pytest

from benchmark.stage3b_pipeline import P1, P2, route
from benchmark.stage3e_extractor import extract
from scripts.generate_stage1e_benchmark import rows
from scripts.run_stage3d import OUT

DAY = '2026-11-15'


@pytest.mark.parametrize('text', [
    'The renewal response is due 2026-11-18 under the agency notice for this unfinished action.',
    'The current action date is November 18, 2026 for the unfinished renewal response.',
    'The agency notice requires that the open renewal response be completed by November 18, 2026.',
    'The required action must be completed by November 18, 2026.',
    'The beneficiary must respond no later than November 18, 2026.',
    'The agency notice requires submission by November 18, 2026.',
])
def test_equivalent_dates(text):
    f=extract(text+' Pending action: Submit the renewal response.',DAY)
    assert f['task_completion_status']['value']=='pending'
    assert f['operative_deadline']['value']=='2026-11-18'
    assert f['days_remaining']['value']==3


@pytest.mark.parametrize('marker', ['Pending action:', 'Required action:', 'Outstanding verification:', 'Documents still needed:'])
def test_verification_markers(marker):
    f=extract('Income verification is due December 5, 2026. '+marker+' Submit income verification.', DAY)
    assert f['days_remaining']['value']==20
    assert f['deadline_candidates'][0]['task_status']=='pending'
    assert f['deadline_candidates'][0]['coverage_consequence'] is None


@pytest.mark.parametrize('background', [
    'The notice was issued on 2026-11-18.',
    'The agency received a signed application on 2026-11-18.',
    'The historical proof response was due 2026-11-18.',
    'A pharmacy appointment is on 2026-11-18.',
    'The appointment about the renewal response is due 2026-11-18.',
    'Income verification is due 2026-11-18.',
    'The current action date is 2026-11-18.',
    'Income verification was completed. Income verification is due 2026-11-18.',
])
def test_incidental_and_completed_dates_do_not_override(background):
    f=extract(background+' Pending action: File a contact note.',DAY)
    assert f['operative_deadline']['value'] is None
    assert route(dict(predicted_priority=P2,confidence=.99),f)['override_criterion'] is None


def test_clock_without_pending_task_and_ambiguous_dates():
    assert extract('The renewal response is due 2026-11-18. All tasks are complete.',DAY)['operative_deadline']['value'] is None
    f=extract('The renewal response is due 2026-11-18. The renewal response is due 2026-12-05. '
              'Pending action: Submit the renewal.',DAY)
    assert f['operative_deadline']['value'] is None and f['deadline_link_unresolved']


def test_competing_clocks_keep_tasks_and_exclude_appointment():
    f=extract('Income verification is due December 5, 2026. Renewal submission is due December 12, 2026. '
              'An appointment is on December 18, 2026. Pending action: Submit income verification and renewal.',DAY)
    assert [c['date'] for c in f['deadline_candidates'] if c['task_link']]==['2026-12-05','2026-12-12']
    assert f['operative_deadline']['value']=='2026-12-05'


def test_unknown_earlier_date_is_not_suppressed_by_later_deadline():
    f=extract('The current action date is 2026-11-18. Income verification is due 2026-12-05. '
              'Pending action: Submit income verification.',DAY)
    assert f['operative_deadline']['value']=='2026-12-05' and f['deadline_link_unresolved']


def test_frozen_threshold_and_output_leakage():
    for due, expected in [('2026-11-22',P1),('2026-11-23',P2)]:
        f=extract(f'The renewal response is due {due}. Pending action: Submit the renewal.',DAY)
        assert route(dict(predicted_priority=P2,confidence=.95),f)['final_priority']==expected
        assert not {'provisional_priority','reference_priority','criterion_ids'} & f.keys()


@pytest.mark.parametrize(('suffix','days'),[
    ('0005',3),('0033',36),('0017',38),('0067',20),('0014',3),('0022',3),('0019',38),
    ('0073',None),('0147',None),('0089',None),('0037',20),('0046',3),
])
def test_all_twelve_diagnosis_anchors(suffix,days):
    cases={r['case_id']:r for r in rows(OUT/'cases.jsonl')}
    f=extract(cases['MD-LOGIC-'+suffix]['narrative'],DAY)
    assert f['days_remaining']['value']==days
    if suffix=='0089':
        assert f['deadline_link_unresolved']
