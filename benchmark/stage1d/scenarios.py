"""Authored multi-factor development scenarios and independent expected decisions."""

from .policy import ADULT

DAY = '2026-11-15'
RENEWAL = 'renewal'
APPLICATION = 'application'
INCOME = 'income_changes_verification'
HOUSEHOLD = 'household_composition'
WORK = 'work_status_reporting'
EXCLUSION = 'work_exceptions_exemptions'
CARE = 'childcare_caregiving'
HOUSING = 'housing_instability'
ACCESS = 'health_access'
DEADLINE = 'application_renewal_deadlines'
SCENARIO_TYPES = (INCOME, HOUSEHOLD, WORK, EXCLUSION, CARE, HOUSING, ACCESS, DEADLINE)

REVIEW = {
    'policy': 'H01_POLICY', 'conflict': 'H02_FACT_CONFLICT', 'clock': 'H03_CLOCK',
    'pathway': 'H04_PATHWAY', 'access': 'H05_ACCESS', 'accommodation': 'H06_ACCOMMODATION',
    'ambiguity': 'H07_LABEL_AMBIGUITY',
}
PRIORITIES = ('P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE')


def clock(id, kind, due, source, *, task_id='main', basis='confirmed', replaces=None):
    return dict(id=id, kind=kind, task_id=task_id, date=due, source=source, basis=basis, replaces=replaces)


def renewal(due):
    return clock('renewal', 'renewal_response', due, 'Agency renewal notice')


def processing(due, source='Department designee signed-receipt processing record'):
    return clock('processing', 'application_processing', due, source)


def barrier(kind, *, resolved=False):
    return dict(kind=kind, task_id='main', prevents_completion=True, workable_route=resolved)


def access(on, *, covered_link=True, blocked=True):
    return dict(date=on, task_id='main', coverage_related=covered_link, blocked=blocked)


def fixture(narrative, action, scenarios, topics, expected, *, day=DAY, clocks=(), reviews=(),
            uncertainty=False, change=False, barriers=(), events=(), gap=False, context=None,
            actor='worker', completed_proof=False):
    case = dict(
        assessment_date=day, narrative=f'{narrative} Pending action for the {actor}. {action}',
        policy_context=dict(jurisdiction='MD', coverage_group=ADULT, topics=list(topics), **(context or {})),
        tasks=[dict(id='main', actor=actor, description=action, state='pending')],
        clocks=list(clocks), completion_barriers=list(barriers), access_events=list(events),
        processing_blocked_by_uncertainty=uncertainty,
        required_change_action_pending=change,
        coverage_status='documented_gap' if gap else 'no_gap_established',
        coverage_remedy_task_id='main' if gap else None,
    )
    if completed_proof:
        case['tasks'].append(dict(id='proof', actor='beneficiary', description='Submit the requested evidence.',
                                  state='completed'))
    criteria = expected.split()
    priority = PRIORITIES[0 if criteria[0].startswith('U') else 1 if criteria[0].startswith('T') else 2]
    return case, dict(scenario_types=list(scenarios), provisional_priority=priority, criterion_ids=criteria,
                      human_review_reasons=[REVIEW[x] for x in reviews])


def development_scenarios():
    return [
        fixture('October payroll is higher than November wages. A current employer letter was submitted and closed the old proof request due Nov 16. The renewal notice says Nov 22 and the wage periods still differ.',
                'Reconcile the periods and complete the renewal.', (INCOME, WORK, DEADLINE),
                ('income_evidence', RENEWAL), 'U1', clocks=(renewal('2026-11-22'),
                clock('proof', 'proof_response', '2026-11-16', 'Proof notice', task_id='proof')),
                completed_proof=True, uncertainty=True, reviews=('conflict',)),
        fixture('A signed application is awaiting decision. The agency gives Nov 23 as the processing target. An inaccessible upload route blocked the employer letter, but the applicant submitted it by phone and staff accepted it.',
                'Complete the application decision.', (INCOME, DEADLINE), ('income_evidence', APPLICATION),
                'T1', clocks=(processing('2026-11-23'),), barriers=(barrier('document_access', resolved=True),)),
        fixture('Seasonal self-employment is $940 net this month and $26,000 projected annually. The worker cannot choose a budget basis. A renewal notice sets Dec 22.',
                'Resolve the income budget basis before completing renewal.', (INCOME, WORK, DEADLINE),
                ('income_evidence', 'income_budget', RENEWAL), 'T2', clocks=(renewal('2026-12-22'),),
                uncertainty=True, reviews=('policy',)),
        fixture('A married member and spouse live together and file separately. The marriage report was submitted, and the spouse’s wages were verified, but the member record still omits the spouse. Renewal is due Dec 19.',
                'Correct the household and update the renewal record.', (HOUSEHOLD, INCOME, DEADLINE),
                ('household', 'record_change', 'income_evidence', RENEWAL), 'T4',
                clocks=(renewal('2026-12-19'),), change=True),
        fixture('Worksheet and tax records disagree on which parent claims a child and where the child stays. Staff cannot choose the member’s household or resolve a possible caretaker pathway. Renewal is due Dec 21.',
                'Resolve custody, tax facts and the applicable pathway.', (HOUSEHOLD, CARE, DEADLINE),
                ('household', RENEWAL), 'T2', clocks=(renewal('2026-12-21'),),
                uncertainty=True, reviews=('conflict', 'pathway')),
        fixture('The worker confirmed that the new co-resident spouse is on the record and compatible income is already verified. A separate routine renewal check remains due Dec 18.',
                'Complete the ordinary renewal check.', (HOUSEHOLD, INCOME, DEADLINE),
                ('household', 'income_evidence', RENEWAL), 'R1', clocks=(renewal('2026-12-18'),)),
        fixture('Warehouse shifts stopped Oct 29. The agency confirms the ordinary income-change report was due Nov 8 and is still required. Coverage remains active and renewal is due Dec 23.',
                'Submit the pending income-change report.', (INCOME, WORK, DEADLINE),
                ('income_evidence', 'record_change', RENEWAL), 'T4', actor='beneficiary',
                clocks=(renewal('2026-12-23'), clock('report', 'ordinary_change_report', '2026-11-08',
                'Income-change reminder')), change=True),
        fixture('A January outreach flyer asks a member who works irregular shifts to prepare work information. Their November renewal succeeded, wages are current and they ask for a general explanation of the flyer.',
                'Answer the general outreach question.', (WORK, EXCLUSION, DEADLINE),
                ('work_request', RENEWAL), 'R1', context={'work_determination_on': '2027-01-05'}),
        fixture('After the employer cut work hours, the current wage record remains unreconciled. A renewal response is due Nov 19. A federal January outreach flyer asks about activity hours by Nov 16.',
                'Reconcile current wages and complete the ordinary renewal response.', (INCOME, WORK, DEADLINE),
                ('income_evidence', 'work_request', RENEWAL), 'U1', clocks=(renewal('2026-11-19'),
                clock('flyer', 'outreach', '2026-11-16', 'General outreach flyer')), uncertainty=True,
                reviews=('conflict',), context={'work_determination_on': '2027-01-10'}),
        fixture('Sole-care hours overlap every agreed renewal callback. No alternative channel for this clarification has been arranged, and coverage is active. The renewal notice gives Dec 17.',
                'Offer a workable callback or asynchronous channel.', (CARE, HOUSEHOLD, DEADLINE),
                ('household', RENEWAL), 'T3', clocks=(renewal('2026-12-17'),),
                barriers=(barrier('caregiving'),), reviews=('accommodation',)),
        fixture('A parent initially could not meet a worker during childcare hours. The agency arranged an accessible call and obtained the needed facts. Existing coverage remains active. Routine renewal review is due Dec 20.',
                'Finish routine renewal review.', (CARE, HOUSEHOLD, DEADLINE), ('household', RENEWAL),
                'R1', clocks=(renewal('2026-12-20'),), barriers=(barrier('childcare', resolved=True),)),
        fixture('A parent currently has no childcare and cannot use either available channel to finish the renewal. The renewal notice gives Nov 20. They also ask whether the same facts lead to a future work exclusion.',
                'Arrange a workable way to finish the renewal and refer the individualized future question.',
                (CARE, EXCLUSION, WORK, DEADLINE), ('work_request', 'household', RENEWAL), 'U1',
                clocks=(renewal('2026-11-20'),), barriers=(barrier('childcare'),), reviews=('policy', 'accommodation'),
                context={'work_determination_on': '2027-01-09'}),
        fixture('A member living in a Maryland shelter could not receive the proof notice at the old address and lacks a lease. The worker cannot confirm the proof date. The separate renewal date is Dec 21 and current coverage is reported active.',
                'Arrange a safe contact channel and verify the proof request or alternative.', (HOUSING, DEADLINE),
                ('housing', RENEWAL), 'T2 T3', clocks=(renewal('2026-12-21'),
                clock('proof', 'proof_response', None, 'Returned mail', basis='unconfirmed')),
                uncertainty=True, barriers=(barrier('mail'),), reviews=('clock', 'accommodation')),
        fixture('A member stays temporarily with friends in Maryland. The agency verified residency and established a reliable online contact channel. The remaining routine renewal check is due Dec 20.',
                'Complete ordinary renewal review.', (HOUSING, DEADLINE), ('housing', RENEWAL),
                'R1', clocks=(renewal('2026-12-20'),), barriers=(barrier('mail', resolved=True),)),
        fixture('A member moved out of a shelter and has not yet corrected their correspondence address. Messages remain accessible online. Verified wages and coverage are unchanged. Renewal is due Dec 26.',
                'Update the outstanding address record.', (HOUSING, INCOME, DEADLINE),
                ('housing', 'record_change', 'income_evidence', RENEWAL), 'T4',
                clocks=(renewal('2026-12-26'),), change=True),
        fixture('The clinic refuses to provide the Nov 20 visit because its eligibility file rejects the member ID. The portal shows active coverage. A separate ordinary income review is due Dec 20.',
                'Reconcile the clinic’s coverage file for the visit.', (ACCESS, INCOME, DEADLINE),
                ('income_evidence', RENEWAL), 'U3', clocks=(renewal('2026-12-20'),),
                events=(access('2026-11-20'),), reviews=('access',)),
        fixture('Procedural termination effective Nov 1 remains recorded. A renewal returned Nov 12 is awaiting reconsideration. The pharmacy has arranged to fill the Nov 17 prescription without delay. The member can receive calls at a shelter.',
                'Process the returned renewal and confirm current coverage circumstances.', (ACCESS, HOUSING, DEADLINE),
                ('reconsideration', 'housing'), 'U2', gap=True,
                events=(access('2026-11-17', blocked=False),), reviews=('access',)),
        fixture('A clinic documents that it cannot deliver Dec 5 treatment because coverage verification fails. The renewal is due Dec 27 and recorded income is consistent.',
                'Resolve the treatment-related coverage verification.', (ACCESS, INCOME, DEADLINE),
                ('income_evidence', RENEWAL), 'T3', clocks=(renewal('2026-12-27'),),
                events=(access('2026-12-05'),)),
        fixture('A member cannot get transport to an upcoming Nov 18 appointment. The clinic can bill the active coverage record. The member asks for a copy of the completed renewal notice.',
                'Send the requested copy of the renewal notice.', (ACCESS, DEADLINE),
                (RENEWAL,), 'R1', events=(access('2026-11-18', covered_link=False),)),
        fixture('A member’s evidence is pending. The agency records that the Nov 18 income-proof deadline was validly extended to Dec 29. A separate renewal response remains due Nov 23.',
                'Coordinate the proof and the separate renewal response.', (INCOME, DEADLINE),
                ('income_evidence', RENEWAL), 'T1', clocks=(renewal('2026-11-23'),
                clock('proof', 'proof_response', '2026-11-18', 'Original request'),
                clock('proof_extension', 'proof_response', '2026-12-29', 'Confirmed extension', replaces='proof'))),
        fixture('The application office says a signed application is pending but cannot confirm whether the local health department or another designee received it. The wage match is verified. The member has a copy but no time standard is documented.',
                'Find signed receipt and the receiving agency before assigning a date.', (INCOME, DEADLINE),
                ('income_evidence', APPLICATION), 'T2',
                clocks=(clock('processing', 'application_processing', None, None, basis='unconfirmed'),),
                uncertainty=True, reviews=('clock',)),
        fixture('A local health department signed-receipt record gives Nov 14 as the processing target and the decision is still pending. A conflicting proof notice has no confirmed date. Childcare interrupts the usual follow-up, but an accessible channel was arranged.',
                'Complete the determination and clarify the proof notice.', (INCOME, CARE, DEADLINE),
                ('income_evidence', APPLICATION), 'U1',
                clocks=(processing('2026-11-14', 'Local health department signed-receipt processing record'),
                        clock('proof', 'proof_response', None, 'Conflicting notice', basis='unconfirmed')),
                barriers=(barrier('childcare', resolved=True),), uncertainty=True, reviews=('clock',)),
        fixture('A renewal began Dec 1 and its Dec 28 response date was formally extended to Feb 10. Wages are already updated following reduced work hours. A general January work email prompted a question and the worker is tracking the renewal extension.',
                'Maintain the extended renewal and answer the general inquiry.', (WORK, INCOME, DEADLINE),
                ('work_request', 'scheduled_renewal', RENEWAL), 'R1', day='2027-01-08',
                clocks=(renewal('2026-12-28'), clock('extension', 'renewal_response', '2027-02-10',
                'Confirmed extension', replaces='renewal')),
                context={'renewal_initiated_on': '2026-12-01', 'work_determination_on': '2027-01-08'}),
        fixture('A member caring for a disabled adult asks about an asserted work exclusion. An ordinary renewal began Mar 3 and remains incomplete and due Mar 16, with online access available. The work determination details are unverified.',
                'Complete the ordinary renewal and refer the individual exclusion question.', (CARE, WORK, EXCLUSION, DEADLINE),
                ('work_request', 'scheduled_renewal', RENEWAL), 'U1', day='2027-03-10',
                clocks=(renewal('2027-03-16'),), reviews=('policy',),
                context={'renewal_initiated_on': '2027-03-03', 'work_determination_on': '2027-03-10'}),
        fixture('A renewal began Jun 28. A work verification notice says Jul 7, but a later portal message contradicts its coverage consequence. The member reports a medically frail basis and the worker cannot resolve the notice. Coverage is active and ordinary renewal is due Aug 10.',
                'Resolve the notice and refer the asserted exclusion for human review.', (WORK, EXCLUSION, ACCESS, DEADLINE),
                ('work_request', 'scheduled_renewal', RENEWAL), 'T2', day='2027-07-02',
                clocks=(renewal('2027-08-10'), clock('work', 'work_reporting', '2027-07-07', 'Conflicting work notice')),
                uncertainty=True, reviews=('policy', 'conflict', 'clock', 'ambiguity'),
                context={'renewal_initiated_on': '2027-06-28', 'work_determination_on': '2027-06-28'}),
        fixture('A signed application filed Dec 29 has a recorded Jan 28 processing target. The applicant asks about an October bill. No current blocked care or absent coverage is reported.',
                'Process the application and record the October bill question.', (ACCESS, DEADLINE),
                ('retroactive_request', APPLICATION), 'T1', day='2027-01-08', clocks=(processing('2027-01-28'),),
                context={'application_filed_on': '2026-12-29'}),
        fixture('A signed Jan 4 application has a recorded Feb 3 processing target. A December bill was submitted. The clinic also reports that care planned for Jan 11 cannot proceed because coverage is unresolved.',
                'Address the current clinic access issue and record the past bill.', (ACCESS, DEADLINE),
                ('retroactive_request', APPLICATION), 'U3', day='2027-01-08', clocks=(processing('2027-02-03'),),
                events=(access('2027-01-11'),), reviews=('access',),
                context={'application_filed_on': '2027-01-04'}),
        fixture('A worker confirms that current state-plan adult-group enrollment was granted after a signed Jan 4 application. The member asks about a December bill and has no current coverage or access problem. A general reply is pending.',
                'Respond to the general past-bill inquiry.', (ACCESS, DEADLINE),
                ('retroactive_request', APPLICATION), 'R1', day='2027-01-20',
                context={'application_filed_on': '2027-01-04', 'adult_group_enrollment_verified': True}),
        fixture('A new worker has variable wages and an unresolved cent-level income threshold question. The records are electronically compatible. A current renewal is due Dec 19 and nothing else is blocking contact or access.',
                'Resolve the threshold interpretation before finishing review.', (INCOME, WORK, DEADLINE),
                ('income_evidence', 'income_table', RENEWAL), 'T2', clocks=(renewal('2026-12-19'),),
                uncertainty=True, reviews=('policy',)),
        fixture('A member reports 70 hours of work and loss of childcare. They ask whether an August work request applies to them, but the notice has no confirmed determination date. The renewal completed automatically. Staff can send a general resource reply while individual applicability remains unknown.',
                'Send the resource reply and refer individual applicability for review.', (WORK, EXCLUSION, CARE, DEADLINE),
                ('work_request', RENEWAL), 'R1', day='2027-08-03', reviews=('policy',),
                clocks=(clock('work', 'work_reporting', '2027-08-09', 'Unconfirmed work request', basis='unconfirmed'),)),
    ]
