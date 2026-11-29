"""New synthetic scenario families on the existing Stage 1D fact contract."""
import random
from datetime import timedelta

from benchmark.stage1d.policy import clock_findings, iso_date, policy_findings
from benchmark.stage1d.scenarios import (
    ACCESS, CARE, DEADLINE, EXCLUSION, HOUSEHOLD, HOUSING, INCOME, WORK,
    access, barrier, clock, fixture,
)
from scripts.generate_stage1d_development import expected_priority
from scripts.generate_stage1e_benchmark import rationale

SEED = 2026112203
VERSION = '0.4.0'
OBSERVED = '2026-11-15'
COUNTS = (67, 66, 67)

# These episodes specify evidence collection mechanisms, not the target priority.
FAMILIES = {
    'tip_pool_cash_reconciliation': (INCOME, WORK, 'income_evidence', 'conflict',
        'A restaurant uses a cash tip pool and a shift ledger that records the payout separately from payroll.',
        'Compare the signed shift ledger to the cash-tip line for the renewal'),
    'final_leave_payout_classification': (INCOME, WORK, 'income_evidence', 'change',
        'A leaving employee received a final paid-leave payout and a separate ordinary wage payment.',
        'Correct the income period attached to the leave payout for the renewal'),
    'dependent_filing_year_rollover': (HOUSEHOLD, INCOME, 'household', 'conflict',
        'The household packet carries a dependent declaration for the previous tax year and a filing declaration for the current year.',
        'Confirm the claimant for the relevant filing year in the renewal'),
    'spouse_temporary_work_lodging': (HOUSEHOLD, HOUSING, 'household', 'change',
        'A spouse sleeps near a temporary job site during shifts and returns to the shared home between rotations.',
        'Update the spouse residence history used in the renewal household review'),
    'subcontractor_invoice_currency': (WORK, INCOME, 'income_evidence', 'clock',
        'A contract worker submitted an invoice in a foreign currency and a bank record showing the settled amount.',
        'Match the settlement amount and invoice date for the pending determination'),
    'concurrent_employer_periods': (WORK, INCOME, 'income_evidence', 'change',
        'A worker accepted a second job and the employers use different pay periods with overlapping statement dates.',
        'Separate the two employers’ earnings intervals for the renewal'),
    'public_institution_release_record': (EXCLUSION, WORK, 'work_request', 'conflict',
        'A release record and a community supervision letter were offered with a question about possible future work-reporting exemptions. The future rule has no verified current compliance consequence.',
        'Resolve the existing renewal identity document discrepancy separately from any future work inquiry'),
    'occupational_rehab_activity_document': (EXCLUSION, ACCESS, 'work_request', 'clock',
        'An occupational rehabilitation service issued attendance notes and the member asks whether the notes could support a future work-reporting exception. No current reporting obligation is established.',
        'Complete the renewal identity attestation without deciding the future work question'),
    'school_closure_upload_access': (CARE, HOUSEHOLD, 'household', 'barrier',
        'A school closure left the member supervising children during the public computer lab’s hours. The renewal requires a signed household statement.',
        'Arrange an accessible submission route for the pending renewal household statement'),
    'home_aide_handoff_witness': (CARE, ACCESS, 'renewal', 'barrier',
        'A person supervising a relative’s home aide can leave only after a witnessed handoff. Their renewal signature must be returned through a usable channel.',
        'Arrange a witnessed signature return for the pending renewal'),
    'shelter_device_recovery': (HOUSING, HOUSEHOLD, 'housing', 'barrier',
        'A shelter resident lost the device containing their identity token. The agency has a recovery channel that needs a separate contact arrangement.',
        'Complete renewal portal recovery so the signed renewal can be submitted'),
    'bus_detour_document_station': (HOUSING, CARE, 'housing', 'barrier',
        'A bridge closure changed the bus route from temporary lodging to the document scanning station. The member needs to submit a signed renewal statement.',
        'Arrange a usable document route for the pending renewal statement'),
    'pharmacy_switch_refill_transfer': (ACCESS, WORK, 'renewal', 'access',
        'A network pharmacy closed unexpectedly and sent the prescribed refill to a different network pharmacy. The new pharmacy needs an enrollment-record correction.',
        'Correct the enrollment record for the transferred prescription refill and continue renewal follow-up'),
    'mobile_imaging_prior_auth_queue': (ACCESS, CARE, 'renewal', 'gap',
        'A mobile imaging appointment was moved to an independent service location, which uses a separate enrollment feed.',
        'Reconcile the independent imaging feed with the agency enrollment record during renewal'),
    'accessible_overlay_proof_clock': (DEADLINE, HOUSEHOLD, 'household', 'extension',
        'The member received a replacement large-print renewal packet and a separate appointment to verify a supporting document. Staff track the two responses independently.',
        'Complete the substantive renewal response and keep the separate proof response on its confirmed schedule'),
    'kiosk_witness_signature': (DEADLINE, INCOME, 'income_evidence', 'closed',
        'A library kiosk recorded the employment document as accepted but obscured the witness line on the separate signature form. Staff notified the member about the missing witness line.',
        'Complete the separate renewal signature response'),
}


def on(days):
    return (iso_date(OBSERVED) + timedelta(days=days)).isoformat()


def render_case(family, band, slot, rng, catalog):
    primary, secondary, topic, mode, event, next_action = FAMILIES[family]
    due_days = rng.choice((-2, 0, 1, 3, 5, 7)) if band == 0 else rng.choice((8, 14, 23, 30)) if band == 1 else 36+slot
    if mode in {'access','gap'} or (band == 1 and mode in {'conflict','change','barrier'}):
        due_days = 36+slot
    due = on(due_days)
    application = family == 'subcontractor_invoice_currency'
    workflow = 'application' if application else 'renewal'
    context = {}
    if application:
        filed = on(min(-1, due_days - 30))
        initial = on(min(-1, due_days - 30) + 30)
        context['application_filed_on'] = filed
        dates = [clock('decision','application_processing',initial,'Agency processing record')]
        date_text = f'The Department designee received a signed application on {filed}. '
        if initial != due:
            dates.append(clock('later_decision','application_processing',due,'Confirmed processing extension',replaces='decision'))
            date_text += f'The department documented a processing extension from {initial} to {due}.'
        else:
            date_text += f'The agency records {due} as the pending decision target.'
        date_text += ' The invoice review must be finished for the pending application determination.'
    else:
        dates = [clock('renewal','renewal_response',due,'Case-specific agency renewal notice')]
        date_text = (f'The renewal response is due {due} under the agency notice. '
                     'The worker must finish the action described below for that renewal. The renewal remains open.')
    if topic == 'work_request':
        context['work_determination_on'] = on(52)
    clauses = [event, date_text]
    criterion = ('U1','T1','R1')[band]
    reviews, barriers, events = [], [], []
    uncertainty = change = gap = completed_proof = False
    if mode == 'conflict':
        uncertainty = band < 2
        clauses.append('The current evidence has a material conflict that prevents the worker from completing the task.'
                       if uncertainty else 'Staff settled the conflicting entries. Only routine verification filing remains.')
        if uncertainty:
            reviews.append('conflict')
        if band == 1:
            criterion = 'T2'
    elif mode == 'change':
        change = band < 2
        clauses.append('The verified report has been received but the required record correction remains open.'
                       if change else 'The verified update is already recorded. Ordinary filing remains.')
        if band == 1:
            criterion = 'T4'
    elif mode == 'barrier':
        barriers = [barrier('document_transport_or_care',resolved=band==2)]
        clauses.append('This barrier still prevents completion of the signed response. A usable alternative does not yet exist.'
                       if band < 2 else 'An authorized alternative is available and the document channel is working.')
        if band < 2:
            reviews.append('accommodation')
        if band == 1:
            criterion = 'T3'
    elif mode == 'access':
        access_date = on((1,12,36)[band]+slot)
        events = [access(access_date,blocked=band<2)]
        clauses.append(f'The prescribed refill is due {access_date}. ' +
                       ('The receiving pharmacy says coverage verification prevents delivery of the refill.'
                        if band<2 else 'The receiving pharmacy has verified coverage and can dispense it on time.'))
        criterion = ('U3','T3','R1')[band]
        if band==0:
            reviews.append('access')
    elif mode == 'gap':
        gap, uncertainty = band==0, band==1
        clauses.append(('The agency confirms current coverage is interrupted. The pending correction can address the interruption.',
                        'Agency and vendor records conflict on active coverage, and the discrepancy blocks completion.',
                        'Agency and vendor confirm active coverage. Routine confirmation filing remains.')[band])
        criterion = ('U2','T2','R1')[band]
        if band<2:
            reviews.append('access' if gap else 'conflict')
    elif mode == 'extension':
        dates += [clock('proof','proof_response',on(1),'Proof notice'),
                  clock('proof_extended','proof_response',on(49+slot),'Agency-confirmed proof extension',replaces='proof')]
        clauses.append(f'The proof response formerly due {on(1)} is separately extended to {on(49+slot)}. '
                       'That proof extension does not replace the renewal response date.')
    elif mode == 'closed':
        completed_proof = True
        dates.append(clock('prior_proof','proof_response',on(0),'Closed attachment task',task_id='proof'))
        clauses.append(f'The submitted evidence closed the earlier task dated {on(0)}. The renewal signature is a separate open task.')
    if band == 2 and mode in {'conflict','change','gap'}:
        next_action = 'File the resolved record for routine renewal follow-up' if not application else 'File the settled invoice documents for the outstanding application determination'
    channel = rng.choice(('telephone case line','secured document portal','regional records counter','authorized helper'))
    clauses.append(f'The case contact log for {on(-5-slot)} lists the {channel}.')
    if INCOME in (primary,secondary):
        clauses.append(f'The recorded monthly wage attestation is ${rng.randrange(825,1950,25):,}.')
    if HOUSEHOLD in (primary,secondary):
        clauses.append(f'The member reports {rng.choice((2,3,4))} residents at the address. That count describes residence.')
    clauses.append(f'Assessment date is {OBSERVED}.')
    case, expected = fixture(' '.join(clauses), next_action+'.', tuple(dict.fromkeys((primary,secondary,DEADLINE))),
        tuple(dict.fromkeys((topic,workflow))),criterion,day=OBSERVED,clocks=dates,reviews=reviews,
        uncertainty=uncertainty,change=change,barriers=barriers,events=events,gap=gap,
        context=context,completed_proof=completed_proof)
    findings = policy_findings(case,catalog)
    clocks = clock_findings(case,findings)
    priority, codes = expected_priority(case,clocks)
    assert (priority,codes)==(expected['provisional_priority'],expected['criterion_ids']), (family,band,priority)
    return dict(case,synthetic_episode=event,workflow=workflow,reference_priority=priority,
                criterion_ids=codes,reference_rationale=rationale(case,codes,clocks),
                policy_references=[{k:f[k] for k in ('rule_id','version','effective_date','status')} for f in findings],
                scenario_template=family,scenario_types=expected['scenario_types'],primary_scenario=primary)


def build(catalog):
    rng = random.Random(SEED)
    generated = []
    for band,count in enumerate(COUNTS):
        extra = set(rng.sample(sorted(FAMILIES),count-4*len(FAMILIES)))
        generated.extend(render_case(f,band,s,rng,catalog)
                         for f in FAMILIES for s in range(4+(f in extra)))
    rng.shuffle(generated)
    return [dict(case_id=f'MD-VAL-{i:04d}',synthetic=True,**r) for i,r in enumerate(generated,1)]
