"""Conservative applicability checks for the Maryland development fixtures."""
from datetime import date


ADULT = 'magi_adult_expansion'
COVERAGE_CLOCKS = {'renewal_response', 'application_processing', 'proof_response', 'reconsideration_response'}
ADMINISTRATIVE_CLOCKS = {'ordinary_change_report', 'outreach'}
FUTURE_EVENT = {
    'MD-F01': 'renewal_initiated_on',
    'MD-F02': 'work_determination_on',
    'MD-F03': 'application_filed_on',
}
# Facts select topics to check. Selection does not establish applicability.
TOPICS = {
    'income_evidence': ('MD-I01', 'MD-I03', 'MD-V01', 'MD-V03'),
    'income_budget': ('MD-I04',),
    'income_table': ('MD-A02', 'MD-A03'),
    'household': ('MD-H01', 'MD-H02', 'MD-A01'),
    'record_change': ('MD-R04',),
    'housing': ('MD-N01', 'MD-V02', 'MD-V03'),
    'application': ('MD-P01', 'MD-P02', 'MD-P03'),
    'renewal': ('MD-R01', 'MD-R02'),
    'reconsideration': ('MD-R03', 'MD-D01'),
    'status_verification': ('MD-N02', 'MD-V04'),
    'scheduled_renewal': ('MD-F01',),
    'work_request': ('MD-F02',),
    'retroactive_request': ('MD-F03',),
}


def iso_date(value):
    return date.fromisoformat(value) if value is not None else None


def applicability(rule, context, as_of, catalog_date):
    """A finding describes rule scope. It never determines a person's benefits."""
    rid = rule['rule_id']
    event_field = FUTURE_EVENT.get(rid)
    event = iso_date(context.get(event_field)) if event_field else as_of
    start = iso_date(rule['effective_date'])
    end = iso_date(rule['valid_through'])
    if context.get('jurisdiction') != rule['jurisdiction']:
        return ('unknown_jurisdiction' if not context.get('jurisdiction') else 'outside_jurisdiction'), event
    if not context.get('coverage_group'):
        return 'unknown_coverage_group', event
    if context['coverage_group'] not in rule['coverage_groups']:
        return 'outside_coverage_group', event
    if start and (as_of < start or (event and event < start)):
        return 'before_effective_date', event
    if end and (as_of > end or (event and event > end)):
        return 'after_verified_window', event
    if event is None:
        return 'unknown_trigger_date', event
    if rid == 'MD-F02':
        # The federal implementation date and Maryland announcement do not verify
        # an individual obligation, exclusion or consequence, even after June 30.
        return 'maryland_transition_unresolved', event
    if event > as_of:
        return 'trigger_not_yet_observed', event
    if rid == 'MD-F01':
        return 'maryland_schedule_unresolved', event
    if rid == 'MD-F03':
        if context.get('adult_group_enrollment_verified') is True:
            return 'federal_scope_confirmed', event
        return 'adult_group_enrollment_unverified', event
    if rule['verification_status'] == 'unresolved':
        return 'policy_interpretation_unresolved', event
    if as_of != catalog_date:
        return 'outside_catalog_observation', event
    if start:
        return 'dated_policy_in_scope', event
    return 'historical_reference', event


def policy_findings(case, catalog):
    """Build a provider-neutral payload from raw facts and versioned sources."""
    context = case['policy_context']
    by_id = {rule['rule_id']: rule for rule in catalog['rules']}
    ids = sorted({rid for topic in context['topics'] for rid in TOPICS[topic]})
    as_of = iso_date(case['assessment_date'])
    findings = []
    for rid in ids:
        rule = by_id[rid]
        status, event = applicability(rule, context, as_of, iso_date(catalog['researched_on']))
        findings.append(dict(rule_id=rid, version=rule['version'], status=status,
                             effective_date=rule['effective_date'], event_date=event.isoformat() if event else None,
                             sources=[catalog['sources'][ref['source_id']]['url'] for ref in rule['source_refs']]))
    return findings


def clock_findings(case, findings):
    """Only documented, task-linked dates can supply a benchmark clock."""
    tasks = {task['id']: task for task in case['tasks']}
    statuses = {finding['rule_id']: finding['status'] for finding in findings}
    observed = iso_date(case['assessment_date'])
    clocks = {clock['id']: clock for clock in case['clocks']}
    confirmed_extensions = {
        clock['id']: clock['replaces']
        for clock in clocks.values()
        if clock.get('replaces') in clocks and clock['basis'] == 'confirmed'
        and clock['date'] is not None and clock['source']
        and clocks[clock['replaces']]['date'] is not None
        and iso_date(clock['date']) > iso_date(clocks[clock['replaces']]['date'])
        and clock['task_id'] == clocks[clock['replaces']]['task_id']
        and clock['kind'] == clocks[clock['replaces']]['kind']
    }
    replaced = set(confirmed_extensions.values())
    result = []
    for clock in clocks.values():
        task = tasks[clock['task_id']]
        kind = clock['kind']
        due = iso_date(clock['date'])
        if task['state'] == 'completed':
            status = 'task_completed'
        elif clock['id'] in replaced:
            status = 'replaced'
        elif task['state'] != 'pending' or (clock.get('replaces') and clock['id'] not in confirmed_extensions):
            status = 'clock_unresolved'
        elif kind in ADMINISTRATIVE_CLOCKS:
            status = 'administrative_only'
        elif kind == 'work_reporting':
            status = statuses.get('MD-F02', 'policy_scope_unverified')
        elif kind not in COVERAGE_CLOCKS or clock['basis'] != 'confirmed' or not due or not clock['source']:
            status = 'clock_unresolved'
        else:
            status = 'operative'
        result.append(dict(clock_id=clock['id'], task_id=task['id'], kind=kind,
                           date=clock['date'], source=clock['source'], status=status,
                           calendar_days=(due - observed).days if status == 'operative' else None))
    return result
