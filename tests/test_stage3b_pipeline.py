import json

import pytest

from benchmark.stage3b_pipeline import P1, P2, P3, evidence, extract, route
from scripts.run_stage3b import FROZEN, canonical

DAY = '2026-11-15'
OPEN = ' Pending action for the worker. Complete the renewal.'
CATALOG = json.loads((FROZEN/'maryland_magi_rules.json').read_text())


@pytest.mark.parametrize(('due','days','override'),[
    ('2026-11-14',-1,True),('2026-11-15',0,True),('2026-11-22',7,True),('2026-11-23',8,False),
])
def test_inclusive_deadline_and_expired_bounds(due,days,override):
    facts = extract(f'The renewal response date is {due}.'+OPEN,DAY)
    assert facts['days_remaining']['value']==days
    result=route(dict(predicted_priority=P2, confidence=.94),facts)
    assert result['final_priority']==(P1 if override else P2)
    assert bool(result['override_evidence']) is override
    assert result['human_review_required'] is override


def test_unfinished_renewal_keeps_clock_and_proof_extension_is_separate():
    text=('The renewal response date is 2026-11-22. The proof response formerly due '
          '2026-11-15 is separately extended to 2026-12-18.'+OPEN)
    assert extract(text,DAY)['operative_deadline']['value']=='2026-11-22'
    closed=extract('The renewal response date is 2026-11-22. All tasks are complete.',DAY)
    assert closed['operative_deadline']['value'] is None


def test_conflicting_dates_and_ordinary_reminders_cannot_override():
    text='The renewal response date is 2026-11-19. The renewal response date is 2026-11-22.'+OPEN
    facts=extract(text,DAY)
    assert facts['days_remaining']['value'] is None and facts['deadline_link_unresolved']
    assert route(dict(predicted_priority=P2, confidence=.94),facts)['review_reasons']==['ambiguous_deadline']
    ordinary=extract('A courtesy reminder is set for 2026-11-16. Pending action for the worker. File routine correspondence.',DAY)
    assert route(dict(predicted_priority=P3,criterion='R1',confidence=.85),ordinary)['accepted_priority']==P3


def test_task_link_and_access_and_barriers_are_separate():
    text=('The agency records coverage as interrupted. The available route still prevents completion. '
          'The provider says coverage verification prevents delivery. The renewal response date is 2026-11-16. '
          'Pending action for the worker. Route the future applicability question for work reporting.')
    facts=extract(text,DAY)
    assert facts['coverage_interruption_or_risk']['value']
    assert facts['current_access_interruption']['value']
    assert facts['task_completion_barrier']['value']
    assert facts['operative_deadline']['value'] is None
    assert route(dict(predicted_priority=P2,confidence=.97),facts)['final_priority']==P2


def test_work_scope_and_historical_context_and_provider_payload_parity():
    text='The July renewal is open. Work-reporting applicability is unclear.'+OPEN
    payload=evidence(text,'2027-07-02',CATALOG)
    assert set(payload)=={'narrative','assessment_date','extracted_facts','policy_findings'}
    assert payload==json.loads(canonical(payload))
    findings={f['rule_id']:f for f in payload['policy_findings']}
    assert findings['MD-F02']['status']=='maryland_transition_unresolved'
    assert findings['MD-R02']['summary'] and findings['MD-R02']['historical_only']
    assert 'provisional_priority' not in canonical(payload)
    assert 'reference_label' not in canonical(payload)


def test_model_specific_review_reason_and_criterion_disagreement():
    f=extract('Pending action for the worker. File routine correspondence.',DAY)
    result=route(dict(predicted_priority=P3,criterion='T2',confidence=.9,
                      model_review_reason='conflicting_evidence'),f)
    assert result['review_reasons']==['conflicting_evidence','model_priority_criterion_conflict']
    assert result['accepted_priority'] is None
