"""Build Stage 3D cases and render evidence using Python only."""
import random
from datetime import timedelta

from benchmark.stage1d.policy import clock_findings, iso_date, policy_findings
from benchmark.stage1d.scenarios import ACCESS, CARE, DEADLINE, EXCLUSION, HOUSEHOLD, HOUSING, INCOME, WORK, clock
from scripts.generate_stage1d_development import expected_priority
from scripts.generate_stage1e_benchmark import rationale

VERSION='0.5.0'
SEED=2026112302
DATE='2026-11-15'

# Each mechanism is independent of the template used to word the timing.
FAMILIES = {
    'employer_identifier_migration': ((INCOME,WORK),'income_evidence','clock','Update the employer identifier on the wage verification'),
    'signed_wage_correction_slip': ((INCOME,),'income_evidence','completion','Process the signed wage correction slip'),
    'dependent_support_declaration': ((HOUSEHOLD,INCOME),'household','conflict','Verify the dependent support declaration'),
    'temporary_guardian_document_match': ((HOUSEHOLD,CARE),'household','clock','Associate the temporary guardian document with the renewal'),
    'union_dispatch_roster': ((WORK,INCOME),'income_evidence','clock','Match the union dispatch roster to the signed application'),
    'night_shift_differential_adjustment': ((WORK,INCOME),'income_evidence','change','Match the night-shift differential to the corrected earnings period'),
    'military_service_document_intake': ((EXCLUSION,WORK),'work_request','conflict','Review the current renewal identity document'),
    'career_center_course_evidence': ((EXCLUSION,WORK),'work_request','clock','File the renewal identity page and finish the separate renewal response'),
    'childcare_cancellation_voice_signature': ((CARE,HOUSEHOLD),'household','barrier','Obtain the renewal signature using an accessible channel'),
    'caregiver_backup_transport': ((CARE,HOUSING),'renewal','barrier','Coordinate submission of the renewal verification form'),
    'unit_number_mail_return': ((HOUSING,HOUSEHOLD),'housing','change','Confirm the correspondence unit number for the renewal'),
    'relocated_document_dropbox': ((HOUSING,CARE),'housing','barrier','Confirm a usable route to submit the required renewal document'),
    'refill_suspension_reversed_claim': ((ACCESS,),'renewal','access','Correct the rejected enrollment response for a prescribed refill'),
    'specialty_pharmacy_insurer_bridge': ((ACCESS,WORK),'renewal','gap','Correct the pharmacy insurer bridge enrollment record'),
    'paper_form_signature_separation': ((DEADLINE,INCOME),'income_evidence','competing','Record the signed renewal response and handle the separate proof response'),
    'missing_signed_receipt_date': ((DEADLINE,),'application','missing','Confirm signed receipt and finish the pending application determination'),
}


def on(days):
    return (iso_date(DATE)+timedelta(days=days)).isoformat()


def components(family, band, index, contrast, style):
    tags, topic, mode, action = FAMILIES[family]
    workflow='application' if 'application' in action else 'renewal'
    active_action=action
    completed=False
    days=(3,20,36)[band]
    if mode in {'conflict','change','barrier','missing'} and band==1 or mode in {'access','gap'}:
        days=38
    if mode=='completion' and band==2:
        active_action='File the completed wage correction slip'
        completed=True
    tasks=[dict(id='main',actor='worker',description=active_action,state='pending')]
    if completed:
        tasks.append(dict(id='correction',actor='worker',description=action,state='completed'))
    if mode=='competing':
        tasks.append(dict(id='proof',actor='beneficiary',description='Submit the separately requested proof',state='pending'))
    kind='application_processing' if workflow=='application' else 'renewal_response'
    signed=on(min(-1, days-30)) if workflow=='application' and not(mode=='missing' and band==1) else None
    raw_target=on(min(-1, days-30)+30) if signed else None
    clocks=[]
    if not completed:
        if signed and raw_target!=on(days):
            clocks=[clock('old',kind,raw_target,'Agency processing record'),
                    clock('main',kind,on(days),'Confirmed processing extension',replaces='old')]
        else:
            missing=mode=='missing' and band==1
            clocks=[clock('main',kind,None if missing else on(days),'Agency notice' if not missing else None,
                          basis='unconfirmed' if missing else 'confirmed')]
    if mode=='competing':
        clocks.extend([clock('proof_old','proof_response',on(2),'Original proof request',task_id='proof'),
                       clock('proof_new','proof_response',on(49),'Approved proof extension',
                             task_id='proof',replaces='proof_old')])
    barrier_open=mode=='barrier' and band<2
    uncertain=mode in {'conflict','gap','missing'} and band==1
    coverage='interrupted' if mode=='gap' and band==0 else 'conflicting reports' if mode=='gap' and band==1 else 'active'
    access_day=on((5,16,37)[band]) if mode=='access' else None
    work_question=EXCLUSION in tags
    verified_document=mode in {'barrier','competing','completion','conflict'}
    observed_context=dict(jurisdiction='MD',coverage_group='magi_adult_expansion',
                   topics=list(dict.fromkeys((topic,workflow))))
    if work_question:
        observed_context['work_determination_on']=on(52)
    return dict(family=family,contrast_id=contrast,style=style,assessment_date=DATE,scenario_types=list(tags),
        workflow=workflow,signed_receipt=signed,contact_log_date=on(-7-index),
        tasks=tasks,clocks=clocks,coverage_status=coverage,barrier_open=barrier_open,
        coverage_consequence=('current interruption may be addressed by correction' if coverage=='interrupted' else None),
        benefit_exception_question='future work-reporting exception' if work_question else None,
        income_or_household_change=('record correction outstanding' if mode=='change' and band<2 else
            'record update completed' if mode=='change' else None),
        required_verification='listed document request' if verified_document else None,
        processing_blocked_by_uncertainty=uncertain,required_change_action_pending=mode=='change' and band<2,
        completion_barriers=[dict(task_id='main',kind='document_or_transport_access',prevents_completion=True,workable_route=not barrier_open)]
                           if mode=='barrier' else [],
        access_events=[dict(task_id='main',date=access_day,coverage_related=True,blocked=band<2)] if access_day else [],
        coverage_remedy_task_id='main' if coverage=='interrupted' else None,
        policy_context=observed_context)


def render(f):
    _,_,mode,_=FAMILIES[f['family']]
    task=f['tasks'][0]['description']
    style=f['style']
    assess=f'Assessment date: {f["assessment_date"]}'
    clauses=[assess+('; agency records show active coverage.' if f['coverage_status']=='active' else '.')]
    if len(f['tasks'])>1 and f['tasks'][1]['state']=='completed':
        clauses.append('The wage correction was completed, and the separate filing action remains open.')
    main=next((k for k in f['clocks'] if k['id']=='main'),None)
    if main is None:
        pass
    elif not main['date']:
        clauses.append('The application is pending, but its signed receipt date is missing, which prevents the worker from identifying the operative deadline.')
    elif f['workflow']=='application':
        if main['replaces']:
            original=f['clocks'][0]['date']
            clauses.append(f'The designee received a signed application on {f["signed_receipt"]} and documented a processing extension from {original} to {main["date"]}.')
        else:
            clauses.append(f'The designee received a signed application on {f["signed_receipt"]} and records {main["date"]} as the pending decision target.')
    else:
        clauses.append({
          'agency':f'The renewal response is due {main["date"]} under the agency notice for this unfinished action.',
          'action_date':f'The current action date is {main["date"]} for the unfinished renewal response.',
          'by_date':f'The agency notice requires that the open renewal response be completed by {main["date"]}.',
        }[style])
    if mode=='competing':
        clauses.append('The proof response formerly due '+f['clocks'][-2]['date']+' is separately extended to '+
                       f['clocks'][-1]['date']+', and this extension applies only to proof.')
    if f['required_verification'] and mode != 'competing':
        clauses.append('The file lists a verification document for this work.')
    if f['coverage_status']=='interrupted':
        clauses.append('The agency confirms current coverage is interrupted and says the pending correction can address it.')
    if f['processing_blocked_by_uncertainty'] and mode!='missing':
        clauses.append('Current records conflict about '+('coverage' if mode=='gap' else 'the required document')+
                       ', and the conflict prevents completion.')
    if f['income_or_household_change']:
        clauses.append('The reported update was received but the required correction remains open.' if f['required_change_action_pending']
                       else 'The reported update is already recorded.')
    if f['completion_barriers']:
        hurdle={
            'childcare_cancellation_voice_signature':'Childcare fell through',
            'caregiver_backup_transport':'Caregiving prevents travel during the document intake hours',
            'relocated_document_dropbox':'The bus no longer stops at the relocated drop box',
        }[f['family']]
        clauses.append(hurdle + (', and no workable submission channel exists yet.' if f['barrier_open']
                                 else ', but an approved alternative now works.'))
    if f['access_events']:
        event=f['access_events'][0]
        clauses.append(f'The refill is due {event["date"]}; '+
                       ('the pharmacy says coverage verification prevents delivery.' if event['blocked']
                        else 'the pharmacy confirmed coverage and can fill it.'))
    if f['benefit_exception_question']:
        clauses.append('The member asks about a future work-reporting exception; no current requirement is verified.')
    # The dated log disambiguates otherwise identical independently generated records in a family.
    clauses.append(f'The case log was updated on {f["contact_log_date"]}.')
    marker={'agency':'Pending action for the worker. ','action_date':'Pending action: ',
            'by_date':'The worker still needs to '}[style]
    clauses.append(marker+(task[0].lower()+task[1:] if style=='by_date' else task)+'.')
    # Preserve every fact while keeping the longest variants to six sentences.
    while len(clauses) > (5 if style == 'agency' else 6):
        # Merge the last two factual clauses before the task marker.
        a,b=clauses[-3:-1]
        clauses[-3:-1]=[a.removesuffix('.')+'; '+b[0].lower()+b[1:]]
    return ' '.join(clauses)


def generate(catalog):
    rng=random.Random(SEED)
    entries=[]
    styles=('agency','action_date','by_date')
    for index in range(66):
        family=list(FAMILIES)[index%len(FAMILIES)]
        style=styles[index%len(styles)]
        entries.extend(components(family,band,index,f'contrast-{index+1:03}',style) for band in range(3))
    entries.extend(components(family,band,index,None,style) for family,band,index,style in (
        ('refill_suspension_reversed_claim',0,66,'by_date'),('unit_number_mail_return',2,67,'action_date')))
    rng.shuffle(entries)
    for i,f in enumerate(entries,1):
        findings=policy_findings(f,catalog)
        clocks=clock_findings(f,findings)
        label,codes=expected_priority(dict(f,coverage_status='documented_gap' if f['coverage_status']=='interrupted'
                                          else 'no_gap_established'),clocks)
        operative=min((c['calendar_days'] for c in clocks if c['status']=='operative'),default=None)
        yield dict(f,case_id=f'MD-LOGIC-{i:04}',synthetic=True,days_remaining=operative,
                   narrative=render(f),reference_priority=label,criterion_ids=codes,
                   reference_rationale=rationale(f,codes,clocks),
                   policy_references=[{k:r[k] for k in ('rule_id','version','effective_date','status')} for r in findings])
