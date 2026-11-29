"""Stage 1E scenario families built on the Stage 1D operational fact contract."""
from datetime import timedelta

from benchmark.stage1d.policy import iso_date
from benchmark.stage1d.scenarios import (
    ACCESS, CARE, DEADLINE, EXCLUSION, HOUSEHOLD, HOUSING, INCOME, WORK,
    access, barrier, clock, fixture, renewal,
)

# Primary stratum, secondary factors, policy topics, scenario-specific event and action.
TEMPLATES = {
    'payroll_reversal': (INCOME, (WORK,), ('income_evidence',),
        'A payroll reversal remains paired with the original direct deposit in the wage import.',
        'Match the reversal to its original payment and reconcile the employer ledger.', 'conflict'),
    'duplicate_contract_payment': (INCOME, (WORK,), ('income_evidence', 'record_change'),
        'A contract payout appears in two wage feeds because the staffing vendor changed.',
        'Trace the transaction identifier across feeds and route the reconciled wage entry.', 'change'),
    'volunteer_stipend_breakout': (INCOME, (WORK, EXCLUSION), ('income_evidence', 'work_request'),
        'A volunteer placement statement lists travel reimbursement and a separate stipend on one line.',
        'Obtain the breakdown needed for the renewal wage review.', 'barrier'),
    'child_income_filing_packet': (HOUSEHOLD, (INCOME,), ('household', 'income_evidence'),
        'A dependent teen received a first paycheck. The renewal packet includes a filing-obligation worksheet.',
        'Associate the dependent filing worksheet with the correct income entry.', 'conflict'),
    'parental_home_return': (HOUSEHOLD, (HOUSING,), ('household', 'housing', 'record_change'),
        'An adult returned to a parent’s residence. The former roommate remains linked to the household record.',
        'Verify and unlink the former roommate from the applicant’s record.', 'change'),
    'guardianship_record_partition': (HOUSEHOLD, (CARE,), ('household', 'record_change'),
        'A temporary guardianship ended and the household system still displays the former guardian’s dependent list.',
        'Reconcile the guardianship end record with the applicant’s household file.', 'conflict'),
    'pay_cycle_conversion': (WORK, (INCOME,), ('income_evidence', 'record_change'),
        'An employer changed from a weekly to a biweekly pay schedule without changing the hourly rate.',
        'Reconcile the converted payment schedule with the renewal wage record.', 'change'),
    'unpaid_leave_return': (WORK, (INCOME, CARE), ('income_evidence', 'work_request'),
        'A beneficiary returned from unpaid family leave. The employer portal offers only a full-quarter activity export.',
        'Arrange a way to obtain a record for the specific period the renewal is reviewing.', 'barrier'),
    'apprenticeship_role_change': (WORK, (INCOME, EXCLUSION), ('income_evidence', 'work_request'),
        'An apprenticeship moved from unpaid classroom sessions to paid placements. The earnings and participation records are separate.',
        'Separate the placement payroll from the training history for the pending renewal.', 'conflict'),
    'tribal_program_record_source': (EXCLUSION, (WORK, HOUSEHOLD), ('work_request', 'household'),
        'A member presents a document from a tribal program while asking about a future work-reporting exclusion. The document does not establish an individual determination.',
        'Route the exclusion inquiry and prepare the household renewal record for review.', 'conflict'),
    'education_term_pause': (EXCLUSION, (WORK,), ('work_request',),
        'A member’s education program had a term pause and issued two different attendance statements. Their separate renewal remains open.',
        'Organize the statements for a specialist response and continue ordinary renewal work.', 'conflict'),
    'benefit_program_code_mismatch': (EXCLUSION, (WORK, INCOME), ('work_request', 'income_evidence'),
        'A member asks whether a SNAP participation record matters to future work reporting. An interface shows two program codes for the same record.',
        'Verify the source record and route the future applicability question.', 'conflict'),
    'school_pickup_identity_call': (CARE, (HOUSEHOLD,), ('household',),
        'A school pickup schedule limits when a guardian can join a renewal identity confirmation call.',
        'Coordinate a confirmation channel accessible to the guardian.', 'barrier'),
    'respite_coverage_document_session': (CARE, (EXCLUSION, WORK), ('work_request',),
        'A caregiver has unpredictable respite coverage and a short document intake session for the ordinary renewal.',
        'Arrange intake around actual respite availability and route the separate work-policy question.', 'barrier'),
    'shared_custody_translation_slot': (CARE, (HOUSEHOLD,), ('household',),
        'Shared-custody handoffs overlap the available interpreter sessions for a dependent-record correction.',
        'Arrange an interpreted session the member can attend.', 'barrier'),
    'safe_alternate_contact': (HOUSING, (CARE,), ('housing',),
        'A temporary lodging program stores mail at a confidential intake desk. An authorized alternate contact is available only after the member approves the channel.',
        'Establish a safe route for delivering and returning the renewal packet.', 'barrier'),
    'returned_forwarded_letter': (HOUSING, (HOUSEHOLD,), ('housing', 'record_change'),
        'A forwarded renewal letter came back after a temporary stay ended. The household and residency confirmations are separate from the correspondence address.',
        'Reconcile the forwarding record with the member’s authorized correspondence address.', 'change'),
    'temporary_absence_cross_state': (HOUSING, (CARE,), ('housing', 'household'),
        'A member is briefly staying out of state to help a relative and reports an intent to return. Two systems store different mailing states.',
        'Reconcile the two mailing-state entries and record the supported residency facts.', 'conflict'),
    'home_infusion_export': (ACCESS, (INCOME,), ('income_evidence',),
        'A home infusion supplier says the renewal-linked payer export is missing the authorization record.',
        'Coordinate correction of the payer export with the supplier.', 'access'),
    'rehabilitation_transfer_identifier': (ACCESS, (HOUSING,), ('housing',),
        'A person who recently moved needs a scheduled rehabilitation session transferred to another location. The receiving office is checking the coverage-linked authorization identifier.',
        'Reconcile the authorization identifier with the receiving rehabilitation office.', 'access'),
    'dental_vendor_cohort_error': (ACCESS, (HOUSEHOLD,), ('household',),
        'A dental vendor shows a different household member in the enrollment roster after a household update.',
        'Have enrollment operations reconcile the vendor roster and the adult member’s coverage record.', 'gap'),
    'batch_import_acknowledgement': (DEADLINE, (INCOME,), ('income_evidence',),
        'An agency batch import acknowledged the renewal questionnaire but kept the corresponding acknowledgement in a technical receipts queue.',
        'Clear the technical receipts queue entry and finish the substantive renewal follow-up.', 'clock'),
    'paired_address_notice_calendar': (DEADLINE, (HOUSING,), ('housing',),
        'A change of correspondence address produced a proof notice and a separate renewal packet. Staff confirmed the proof extension after the authorization code arrived at the new address.',
        'Reconcile the authorization-code receipt with the separately tracked renewal response.', 'extension'),
    'renewal_return_envelope_timestamp': (DEADLINE, (HOUSEHOLD, ACCESS), ('household',),
        'An intake record preserves the delivery timestamp of a renewal return envelope containing a household update.',
        'Reconcile the intake timestamp and process the independent renewal task.', 'gap'),
}


def make_example(template_id, band, slot, rng):
    primary, secondary, topics, opening, action, mode = TEMPLATES[template_id]
    # A small prospective cohort tests unresolved policy status. Its operative
    # ordinary deadlines are explicit agency-recorded facts in the fixtures.
    observed = '2027-07-02' if template_id in {
        'tribal_program_record_source', 'education_term_pause', 'benefit_program_code_mismatch',
    } else '2026-11-15'

    def on(days):
        return (iso_date(observed) + timedelta(days=days)).isoformat()

    context, reviews = {}, []
    if 'work_request' in topics:
        context['work_determination_on'] = observed if observed >= '2027-01-01' else on(52)
        opening += (' Work-related outreach or verification has no confirmed individual consequence in this record.'
                    if observed >= '2027-01-01' else
                    ' The prospective work-reporting inquiry has no current compliance action.')
        if observed >= '2027-01-01':
            reviews.append('policy')

    days = rng.choice((0, 1, 2, 4, 6, 7)) if band == 0 else rng.choice((8, 12, 17, 23, 30)) if band == 1 else 35 + slot
    if mode not in {'clock', 'extension'} and (band == 1 or mode in {'access', 'gap'}):
        days = 35 + slot
    application = template_id in {'payroll_reversal', 'temporary_absence_cross_state',
                                  'rehabilitation_transfer_identifier'}
    if application:
        filing = min(-1, days - 30)
        details = [f'The department designee received a signed application on {on(filing)}.']
        context['application_filed_on'] = on(filing)
        original = clock('processing', 'application_processing', on(filing + 30), 'Agency processing record')
        clocks = [original]
        if days > filing + 30:
            clocks.append(clock('processing_extension', 'application_processing', on(days),
                                'Agency-confirmed processing extension', replaces='processing'))
            details.append(f'The agency documented an extension for time needed to reconcile the record, '
                           f'from {on(filing + 30)} to {on(days)}.')
        else:
            details.append(f'The agency records {on(days)} as the pending decision target.')
    else:
        clocks = [renewal(on(days))]
        details = [f'The agency’s ordinary renewal response date is {on(days)}.']
    criteria = ('U1', 'T1', 'R1')[band]
    barriers, events = [], []
    uncertainty = change = gap = completed_proof = False
    if mode == 'barrier':
        barriers = [barrier('completion_channel', resolved=band == 2)]
        details.append('The available route still prevents completion and an accessible option needs arranging.'
                       if band < 2 else 'Staff and the member confirmed a workable route is now in use.')
        if band < 2:
            reviews.append('accommodation')
        if band == 1:
            criteria = 'T3'
    elif mode == 'conflict':
        uncertainty = band < 2
        details.append('Two source entries materially conflict, and the worker cannot finish the reconciliation.'
                       if uncertainty else 'Source entries were reconciled and ordinary file handling remains.')
        if uncertainty:
            reviews.append('conflict')
        if band == 1:
            criteria = 'T2'
    elif mode == 'change':
        change = band < 2
        details.append('The required update was reported but has yet to be reflected in the operative record.'
                       if change else 'The supported update is already in the operative record. Routine follow-through remains.')
        if band == 1:
            criteria = 'T4'
    elif mode == 'access':
        date = on((slot % 7) + (1, 12, 34)[band])
        events.append(access(date, blocked=band < 2))
        details.append(f'The coverage-linked service is due {date}. ' +
                       ('The provider says coverage verification prevents delivery.' if band < 2 else
                        'The provider confirms the service can proceed.'))
        if band == 0:
            reviews.append('access')
        criteria = ('U3', 'T3', 'R1')[band]
    elif mode == 'gap':
        gap, uncertainty = band == 0, band == 1
        details.append(('The agency records current coverage as interrupted and confirms this pending correction can address it.',
                        'Agency records conflict about current coverage, blocking the pending correction.',
                        'The worker checked both systems and confirmed active coverage. Ordinary record follow-up remains.')[band])
        if band < 2:
            reviews.append('access' if gap else 'conflict')
        criteria = ('U2', 'T2', 'R1')[band]
    elif mode == 'extension':
        clocks.extend([clock('old_proof', 'proof_response', on(2), 'Original proof notice'),
                       clock('proof_extension', 'proof_response', on(43 + slot),
                             'Agency-confirmed proof extension', replaces='old_proof')])
        details.append(f'The proof response formerly due {on(2)} is separately extended to {on(43 + slot)}.')
    else:
        completed_proof = True
        clocks.append(clock('closed_response', 'proof_response', on(1), 'Closed response record', task_id='proof'))
        details.append(f'The submitted response closed the earlier task dated {on(1)}.')

    beneficiary = {}
    if INCOME in (primary, *secondary):
        wages = rng.randrange(840, 1940, 25)
        beneficiary['reported_monthly_wages_usd'] = wages
        details.append(f'The current intake lists reported monthly wages of ${wages:,}.')
    if WORK in (primary, *secondary):
        hours = rng.randrange(30, 115, 5)
        beneficiary['self_reported_activity_hours_last_completed_month'] = hours
        details.append(f'The member reports {hours} activity hours in the previous completed calendar month.')
    if HOUSEHOLD in (primary, *secondary):
        size = rng.choice((2, 3, 4))
        beneficiary['reported_people_at_address'] = size
        details.append(f'The member reports {size} people at their address. The count is a residence report.')
    if EXCLUSION in (primary, *secondary):
        beneficiary['work_policy_determination_on_file'] = None
    # Contact-channel and raw evidence variation are independent of the intended band.
    channels = ('secure portal', 'agency callback', 'authorized representative', 'intake desk')
    channel = rng.choice(channels)
    details.append(f'A contact entry dated {on(-2 - slot)} lists the {channel} as the route to the case log.')
    raw, annotation = fixture(' '.join([opening, *details]), action,
                              tuple(dict.fromkeys((primary, *secondary, DEADLINE))),
                              (*topics, 'application' if application else 'renewal'),
                              criteria, day=observed, clocks=clocks, reviews=reviews, uncertainty=uncertainty,
                              change=change, barriers=barriers, events=events, gap=gap, context=context,
                              completed_proof=completed_proof)
    raw['administrative_context'] = dict(reported_channel=channel, episode=opening,
                                         workflow='application' if application else 'renewal')
    raw['reported_beneficiary_facts'] = beneficiary
    return raw, dict(annotation, primary_scenario=primary, scenario_template=template_id)
