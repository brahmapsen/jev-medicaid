"""Extension linkage and regression tests for the Stage 3E-C candidate."""
from pathlib import Path

import pytest

from benchmark.stage3b_pipeline import P1, P2, route
from benchmark.stage3e_safe_extractor import extract
from scripts.generate_stage1e_benchmark import read_json, rows
from scripts.run_stage3d import OUT

DAY='2026-11-15'
APP='The designee received a signed application on 2026-11-01. '
APP_TASK=' Pending action: Complete the pending application determination.'
RENEWAL='The renewal response is due 2026-11-18. '
RENEW_TASK=' Pending action: Submit the renewal response.'
OLD=Path(__file__).resolve().parents[1]/'benchmark/stage3e/regression/v1.0.0/safety_stop.json'


def check(text, *, due=None, ext=None, unresolved=False, override=False):
    facts=extract(text,DAY)
    assert facts['pending_task']['value'] and facts['task_completion_status']['value']=='pending'
    assert facts['operative_deadline']['value']==due
    assert facts['deadline_link_unresolved'] is unresolved
    assert [x['status'] for x in facts['extension_links']]==([] if ext is None else ext)
    assert all(x['coverage_consequence'] is None for x in facts['deadline_candidates'])
    result=route(dict(predicted_priority=P2,confidence=.99),facts)
    assert (result['final_priority']==P1) is override
    assert result['human_review_required'] is (override or unresolved)
    return facts


def test_exact_stage3eb_failure_and_positive_counterpart():
    frozen_failure=read_json(OLD)['negative_control']
    check(frozen_failure['narrative'],ext=['unrelated_appointment'],unresolved=True)
    check(frozen_failure['narrative'].replace('appointment extension','application processing extension'),
          due='2026-11-18',ext=['linked'],override=True)


@pytest.mark.parametrize('task,body,expected',[
    (RENEW_TASK,RENEWAL+'The agency confirms the renewal response deadline was extended from 2026-11-18 to 2026-12-10.',
     '2026-12-10'),
    (' Pending action: Submit income verification.',
     'Income verification is due 2026-11-18. The agency confirms income verification was extended from 2026-11-18 to 2026-12-09.',
     '2026-12-09'),
])
def test_explicit_same_task_extension_supersedes_original(task,body,expected):
    f=check(body+task,due=expected,ext=['linked'])
    assert [c['date'] for c in f['deadline_candidates']]==[expected]
    assert f['deadline_candidates'][0]['replaces_date']=='2026-11-18'


def test_separate_tasks_keep_original_urgent_clock():
    text=(RENEWAL+'The agency documents income verification was extended from 2026-11-17 to 2026-12-09. '
          'Pending action: Submit the renewal response and income verification.')
    f=check(text,due='2026-11-18',ext=['linked'],override=True)
    assert {(c['kind'],c['date']) for c in f['deadline_candidates']}=={
        ('proof','2026-12-09'),('renewal','2026-11-18')}


@pytest.mark.parametrize('sentence',[
    'The agency documented an appointment extension from 2026-11-16 to 2026-11-18.',
    'The appointment was rescheduled from 2026-11-16 to 2026-11-18.',
])
def test_appointment_change_cannot_replace_real_urgent_deadline(sentence):
    check(RENEWAL+sentence+RENEW_TASK,due='2026-11-18',ext=['unrelated_appointment'],override=True)


def test_appointment_in_same_paragraph_and_independent_processing_target():
    text=APP+'The agency records 2026-12-05 as the pending decision target. '
    check(text+'The appointment was rescheduled to 2026-11-18.'+APP_TASK,
          due='2026-12-05',ext=['unrelated_appointment'])


def test_completed_and_historical_extensions_are_excluded():
    check('Income verification was completed. The agency confirms income verification was extended from 2026-11-16 '
          'to 2026-11-18. Pending action: File the completed verification.',ext=['closed_task'])
    check(APP+'The historical application processing extension from 2026-11-16 to 2026-11-18 was rescinded.'
          +APP_TASK,ext=['historical'],unresolved=True)


@pytest.mark.parametrize('sentence',[
    'The agency approved an extension from 2026-11-18 to 2026-12-05.',
    'The renewal response deadline was extended from 2026-11-18 to 2026-12-05.',
    'The agency says a renewal response extension was requested from 2026-11-18 to 2026-12-05.',
    'The agency says the renewal response was extended from 2026-12-05 to 2026-11-18.',
])
def test_unspecified_source_or_invalid_dates_route_without_override(sentence):
    check(RENEWAL+sentence+RENEW_TASK,ext=['unresolved'],unresolved=True)


def test_distinct_open_proof_and_renewal_with_unspecified_extension():
    text=(RENEWAL+'Income verification is due 2026-11-20. The agency documented an extension '
          'from 2026-11-18 to 2026-12-05. Pending action: Submit the renewal and income verification.')
    check(text,ext=['unresolved'],unresolved=True)


def test_conflicting_renewal_extensions_and_unclear_original_dates():
    text=(RENEWAL+'The agency confirms the renewal response was extended from 2026-11-18 to 2026-12-05. '
         'The agency confirms the renewal response was extended from 2026-11-18 to 2026-12-08.')
    check(text+RENEW_TASK,ext=['unresolved','unresolved'],unresolved=True)
    check(RENEWAL+'The renewal response is due 2026-11-21.'+RENEW_TASK,unresolved=True)


def test_future_effective_extension_does_not_replace_current_renewal():
    text=(RENEWAL+'The agency confirms the renewal response was extended from 2026-11-18 to 2026-12-05 '
          'effective on 2026-11-17.'+RENEW_TASK)
    check(text,due='2026-11-18',ext=['not_yet_effective'],override=True)


def test_distinct_verification_extension_keeps_other_verification_clock():
    text=('Residency verification is due 2026-11-18. Income verification is due 2026-11-18. '
          'The agency confirms income verification was extended from 2026-11-18 to 2026-12-06. '
          'Pending action: Submit residency verification and income verification.')
    f=check(text,due='2026-11-18',ext=['linked'],override=True)
    assert {(x['task_key'],x['date']) for x in f['deadline_candidates']}=={
        ('residency verification','2026-11-18'),('income verification','2026-12-06')}


def test_all_frozen_stage3d_operative_days_reproduce():
    cases=rows(OUT/'cases.jsonl')
    assert len(cases)==200
    for c in cases:
        facts=extract(c['narrative'],c['assessment_date'])
        assert facts['days_remaining']['value']==c['days_remaining'],c['case_id']
        assert not {'reference_priority','reference_rationale','criterion_ids'} & facts.keys()
