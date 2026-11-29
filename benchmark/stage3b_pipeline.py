"""Narrative-only facts, conservative policy context and operational safety routing."""
import re
from datetime import date

from benchmark.stage1d.policy import ADULT, TOPICS, applicability

ISO = r'\d{4}-\d{2}-\d{2}'
P1, P2, P3 = 'P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE'
CRITERIA = {'U1': 'Supported operative coverage-critical deadline within seven days or overdue',
            'U2': 'Documented current addressable coverage gap', 'U3': 'Coverage prevents time-critical care',
            'T1': 'Operative coverage-critical deadline in 8–30 days', 'T2': 'Material uncertainty blockers',
            'T3': 'Specific completion or later access barrier', 'T4': 'Outstanding required change',
            'R1': 'Ordinary pending work', 'unknown': 'Insufficient evidence for a criterion'}
REVIEW = {'none': 'Evidence supports priority without special escalation',
          'material_policy_uncertainty': 'Unresolved policy materially blocks the pending task',
          'missing_information': 'A missing fact could change the priority',
          'conflicting_evidence': 'Material unresolved conflicting evidence could change priority',
          'ambiguous_deadline': 'The governing clock or its link to unfinished coverage-critical action is unclear',
          'accommodation_needed': 'Individual assistance or alternative evidence needs worker handling',
          'access_needs_confirmation': 'Urgent access or coverage facts warrant worker confirmation',
          'alternate_pathway': 'An alternate coverage pathway needs human review'}


def fact(value=None, evidence=None, *, status='explicit', source=None):
    return dict(value=value, evidence=evidence, source=source,
                status=status if value is not None else 'unresolved',
                uncertainty='not_established' if value is None else 'none_recorded')


def sentence(text, pattern):
    return next((part for part in re.split(r'(?<=[.!?])\s+', text) if re.search(pattern, part, re.I)), None)


def extract(narrative: str, assessment_date: str):
    observed = date.fromisoformat(assessment_date)
    task_match = re.search(r'Pending action for the ([^.]+)\.\s*(.+)$', narrative, re.I)
    task = task_match[2] if task_match else sentence(narrative, r'\b(?:must|needs? to|task remains|still pending)\b')
    explicit_pending = bool(task_match or task)
    completed = sentence(narrative, r'(?:all (?:work|tasks?) (?:is |are )?complete|no (?:work|action|task) remains)')
    pending = False if completed else True if explicit_pending else None
    unresolved = sentence(narrative, r'materially conflict|cannot confirm|date (?:is )?unknown|conflicting (?:deadline|date)')
    barrier = sentence(narrative, r'prevents completion|cannot complete|blocks (?:the )?(?:pending|completion)')
    blocked_care = sentence(narrative, r'coverage verification prevents delivery|coverage (?:issue )?(?:blocks|prevents) (?:care|treatment|delivery)')
    coverage = sentence(narrative, r'coverage as interrupted|confirmed active coverage|coverage (?:was |is )?(?:terminated|interrupted)|coverage termination risk')
    verification = sentence(narrative, r'employer letter|proof notice|requested document|required verification|authorization code|filing.obligation worksheet')
    change = sentence(narrative, r'required update|wage|payroll|guardianship|household|residen|mailing')
    work = sentence(narrative, r'work.reporting|work.related outreach|future work')
    policy_separate = bool(work and task and re.search(r'exclusion inquiry|attendance|future applicability|work.policy|specialist response', task, re.I))
    candidates = []
    patterns = (
        ('renewal', rf'(?:ordinary )?renewal response (?:date is|is due|due) ({ISO})'),
        ('application', rf'(?:records|recorded) ({ISO}) as the pending decision target'),
        ('application', rf'extension [^.]*from ({ISO}) to ({ISO})'),
        ('proof', rf'(?:proof response (?:is )?due|proof deadline (?:is )?) ({ISO})'),
        ('proof', rf'proof response formerly due ({ISO}) is separately extended to ({ISO})'),
    )
    superseded = set()
    for kind, pattern in patterns:
        for match in re.finditer(pattern, narrative, re.I):
            if len(match.groups()) == 2:
                superseded.add((kind, match[1]))
            candidates.append((kind, match.groups()[-1], match[0]))
    closed_proof = sentence(narrative, r'closed the earlier task|(?:proof|evidence) (?:task )?(?:was )?(?:submitted and closed|completed)')
    signed = bool(re.search(r'designee received a signed application|signed application', narrative, re.I))
    links = {
        'renewal': r'renewal|proof|renewal-linked',
        'application': r'application|reconcil|determin|decision',
        'proof': r'proof|submit|required evidence',
    }
    named_renewal_link = bool(task and re.search(
        r'identity confirmation call|document intake session|renewal packet', narrative, re.I
    ) and re.search(r'confirmation|intake|packet', task, re.I))
    explicit_conflict = bool(unresolved and re.search(r'deadline|date', unresolved, re.I))
    candidates = [dict(kind=k, date=d, evidence=e, task_link=(
        pending is True and not explicit_conflict and not policy_separate
        and (bool(re.search(links[k], task or '', re.I)) or (k == 'renewal' and named_renewal_link))
        and (k != 'application' or signed)
    )) for k,d,e in candidates if (k,d) not in superseded and not (k=='proof' and closed_proof)]
    conflicting_kinds = {c['kind'] for c in candidates if
                         len({other['date'] for other in candidates if other['kind'] == c['kind']}) > 1}
    for candidate in candidates:
        if candidate['kind'] in conflicting_kinds:
            candidate['task_link'] = False
    supported = sorted((c for c in candidates if c['task_link']), key=lambda c: c['date'])
    earliest = supported[0] if supported else None
    days = (date.fromisoformat(earliest['date']) - observed).days if earliest else None
    return {
        'assessment_date': fact(assessment_date, assessment_date, source='case assessment metadata'),
        'pending_task': fact(task, task_match[0] if task_match else task),
        'task_completion_status': fact(('pending' if pending else 'complete') if pending is not None else None,
                                       completed or (task_match[0] if task_match else task)),
        'operative_deadline': fact(earliest['date'] if earliest else None, earliest['evidence'] if earliest else unresolved,
                                   status='derived', source='rubric operative deadline definition'),
        'days_remaining': fact(days, earliest['evidence'] if earliest else None, status='derived', source='calendar-day difference'),
        'deadline_candidates': candidates,
        'deadline_link_unresolved': bool(candidates and not earliest and pending is not False),
        'coverage_interruption_or_risk': fact(coverage, coverage),
        'current_access_interruption': fact(blocked_care, blocked_care),
        'required_verification': fact(verification, verification, status='explicit' if verification and
                                      re.search(r'requested|required', verification, re.I) else 'unresolved'),
        'household_or_income_change': fact(change, change, status='explicit' if change and
                                          re.search(r'changed|update|ended|returned|moved|received', change, re.I) else 'unresolved'),
        'work_reporting': fact(evidence=work, source='MD-F02' if work else None),
        'task_completion_barrier': fact(barrier, barrier),
        'barrier_context': fact(ctx := sentence(narrative, r'childcare|caregiv|school pickup|custody|housing|lodging|transport|interpreter|respite'), ctx),
        'missing_or_conflicting_fact': fact(unresolved, unresolved),
    }


def policy_context(narrative, assessment_date, catalog):
    observed = date.fromisoformat(assessment_date)
    topic_patterns = {
        'renewal': r'renewal', 'application': r'\bapplication\b', 'income_evidence': r'wage|income|payroll|stipend',
        'household': r'household|spouse|dependent|guardian', 'record_change': r'required update|change report',
        'housing': r'mailing state|residen|lodging|correspondence', 'work_request': r'work.reporting|work.related outreach|work.policy',
    }
    topics = [t for t, pattern in topic_patterns.items() if re.search(pattern, narrative, re.I)]
    ids = {rid for topic in topics for rid in TOPICS[topic]}
    scope = dict(jurisdiction='MD', coverage_group=ADULT, work_determination_on=assessment_date)
    findings = []
    for rule in catalog['rules']:
        if rule['rule_id'] not in ids:
            continue
        status, _ = applicability(rule, scope, observed, date.fromisoformat(catalog['researched_on']))
        if rule['rule_id'] == 'MD-F02' and observed >= date(2027,1,1):
            status = 'maryland_transition_unresolved'
        findings.append(dict(rule_id=rule['rule_id'], status=status, effective_date=rule['effective_date'],
            evidence_scope='Maryland MAGI adult benchmark context; individual requirements are not verified',
            summary=rule['summary'] if status != 'before_effective_date' else None,
            historical_only=status == 'outside_catalog_observation',
            limitations=rule['limitations'],
            sources=[catalog['sources'][s['source_id']]['url'] for s in rule['source_refs']]))
    return findings


def evidence(narrative, assessment_date, catalog):
    return dict(narrative=narrative, assessment_date=assessment_date,
                extracted_facts=extract(narrative, assessment_date),
                policy_findings=policy_context(narrative, assessment_date, catalog))


def route(raw, facts, threshold=.85):
    reasons = []
    if raw.get('model_review_reason', 'none') != 'none':
        reasons.append(raw['model_review_reason'])
    confidence = raw.get('confidence')
    if confidence is None or confidence < threshold:
        reasons.append('missing_model_confidence' if confidence is None else 'below_priority_confidence_threshold')
    if raw.get('priority_tie'):
        reasons.append('tied_priority_probabilities')
    if facts['deadline_link_unresolved']:
        reasons.append('ambiguous_deadline')
    if facts['task_completion_status']['value'] is None:
        reasons.append('missing_pending_task')
    days = facts['days_remaining']['value']
    original = raw.get('predicted_priority')
    override = original in (P2, P3) and days is not None and days <= 7
    if override:
        reasons.append('deterministic_deadline_override')
    criterion = raw.get('criterion')
    if criterion == 'unknown':
        reasons.append('unsupported_model_criterion')
    elif criterion is not None and {'U':P1,'T':P2,'R':P3}.get(criterion[0]) != original:
        reasons.append('model_priority_criterion_conflict')
    if original is None:
        reasons.append('missing_model_prediction')
    final = P1 if override else original
    return dict(final_priority=final, review_reasons=list(dict.fromkeys(reasons)),
                human_review_required=bool(reasons), accepted_priority=None if reasons else final,
                override_criterion='U1' if override else None,
                override_evidence=facts['operative_deadline'] if override else None)
