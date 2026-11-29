"""Offline synthetic benchmark generation. No application, DB, provider or classifier imports."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 11, 15)
DEFAULT_SEED = 20261115
VERSION = '0.1.0'
FAMILIES = ['renewal_proof', 'renewal_review', 'application_clock', 'coverage_gap',
            'medication_access', 'reconsideration', 'threshold_boundary', 'variable_income',
            'income_conflict', 'household_change', 'housing_barrier', 'language_barrier',
            'unknown_deadline', 'extended_deadline', 'electronic_match', 'ex_parte_question',
            'income_components', 'separate_return_spouse', 'zero_income', 'status_opportunity']


def iso(days):
    return (AS_OF + timedelta(days=days)).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def member(pid, age, relation='self', applying=True):
    return dict(person_id=pid, age_years=age, lives_with_applicant=True,
                relationship_to_applicant=relation, expected_tax_filer=True,
                tax_filing_required=None, claimed_by_person_id=None, full_time_student=False,
                dependent_child_coverage=None, applying_for_coverage=applying)


def component(pid, amount, kind='wages', countability='countable'):
    return dict(owner_person_id=pid, income_type=kind, amount_cents=amount,
                frequency='monthly', period_start='2026-11-01', period_end='2026-11-30',
                gross_or_net='net' if kind == 'self_employment' else 'gross',
                countability=countability, evidence_ids=['E1'])


def base(rng, schema):
    c = {'case_id': '', 'synthetic': True, 'as_of_date': AS_OF.isoformat()}
    for group in ['person', 'household', 'income', 'workflow', 'verification', 'changes', 'circumstances']:
        c[group] = {key: None for key in schema['properties'][group]['properties']}
    age = rng.randint(21, 64)
    income = rng.randrange(60000, 170001, 100)
    c['person'].update(person_id='SELF', age_years=age, pregnant=False,
        medicare_part_a_or_b=False, other_coverage_group='none_reported',
        citizenship_status='US_citizen', residency_state='MD',
        residency_intent='Lives in Maryland and intends to remain.', institutionalized=False)
    c['household'].update(members=[member('SELF', age)], tax_filing_status='single',
        tax_year=2026, tax_dependent_ids=[], computed_size=1,
        computation_basis='Self, no spouse or dependents reported; expected single tax filer.')
    c['income'].update(components=[component('SELF', income)], monthly_magi_cents=income,
        projected_annual_magi_cents=income*12, budget_basis='current_monthly_stable_report',
        disregard_applied=False, threshold_table_id='MD_ADULT_MONTHLY_2026_02_01')
    c['workflow'].update(kind='renewal', coverage_group='magi_adult_expansion',
        eligibility_period_end='2026-12-31', renewal_form_date='2026-10-01',
        renewal_due_date=iso(35), ex_parte_status='failed')
    c['verification']['items'] = [dict(evidence_id='E1', topic='income', status='requested',
        electronic_source='synthetic_wage_match', electronic_result='unavailable',
        attested_value=f'{income} USD cents monthly', discrepancy=None,
        requested_proof='Employer letter or current pay records; alternatives available.',
        electronic_checked_date=iso(-3), notice_date=iso(-2), received_date=iso(-1),
        due_date=iso(35), submitted_date=None, extended_due_date=None,
        extension_basis=None, receipt_basis='Actual receipt recorded.', assistance=None)]
    c['changes']['events'] = []
    c['circumstances'].update(housing_instability=False, contact_barriers=[])
    op = dict(locality=rng.choice(['Baltimore', 'Frederick', 'Salisbury', 'Rockville', 'Cumberland', 'Hagerstown']),
        occupation=rng.choice(['retail associate', 'food-service worker', 'warehouse worker', 'cleaner', 'delivery worker']),
        coverage_status='active_reported', coverage_status_basis='Beneficiary reports coverage is currently active.',
        pending_action='Provide requested income evidence so the renewal can be completed.',
        action_actor='beneficiary_and_worker', pending_since=iso(-2),
        active_deadline=dict(date=iso(35), kind='renewal', basis='Date on recorded renewal notice.'),
        material_uncertainties=[], completion_barriers=[], access_events=[],
        notes=[], confirmed_extension=None, gap_addressable=False,
        change_action_pending=False)
    meta = dict(policy_rule_refs=['MD-A01', 'MD-R02', 'MD-V01', 'MD-V03'],
        policy_open_question_refs=[], human_review_reasons=[])
    return c, op, meta


def set_due(c, op, days):
    due = iso(days)
    c['workflow']['renewal_due_date'] = due
    c['workflow']['renewal_form_date'] = (date.fromisoformat(due)-timedelta(days=60)).isoformat()
    op['active_deadline']['date'] = due
    for v in c['verification']['items']:
        v['due_date'] = due
        # Supplied notice facts; no invented universal proof-response interval.
        notice = min(AS_OF-timedelta(days=12), date.fromisoformat(due)-timedelta(days=20))
        v.update(notice_date=notice.isoformat(), received_date=(notice+timedelta(days=1)).isoformat())
    return due


def electronic(c):
    v = c['verification']['items'][0]
    v.update(status='electronically_verified', electronic_result='compatible',
             requested_proof=None, due_date=None, submitted_date=None)


def make_case(family, i, rng, schema, limits):
    c, o, m = base(rng, schema)
    m['scenario_family'] = family
    if family in {'renewal_proof', 'renewal_review'}:
        set_due(c, o, [-2, 0, 1, 7, 8, 14, 30, 31, 35, 40][i])
        if family == 'renewal_review':
            c['verification']['items'][0].update(status='submitted_pending_review',
                submitted_date=iso(-2), due_date=None)
            o['pending_action'] = 'Review the submitted employer letter and finish the renewal; no further file is currently requested.'
            o['action_actor'] = 'worker'
            o['notes'].append('An earlier proof request has been answered; the renewal date remains the active clock.')
    elif family == 'application_clock':
        days = [-3, 0, 1, 7, 8, 10, 14, 20, 25, 29][i]
        received = iso(days-30)
        c['workflow'].update(kind='application', application_received_date=received,
            application_signed=True, receiving_agency='department_or_designee',
            renewal_due_date=None, renewal_form_date=None, eligibility_period_end=None,
            ex_parte_status='not_applicable')
        electronic(c)
        o.update(coverage_status='unknown', coverage_status_basis='No current coverage status has been supplied; absence of coverage is not asserted.',
            active_deadline=dict(date=iso(days), kind='application_processing', basis='Agency record: Department/designee other than local health department; 30-day processing target.'),
            pending_action='Complete the signed application determination; required evidence is available.',
            action_actor='worker', pending_since=received)
        m['policy_rule_refs'] = ['MD-A01', 'MD-P01', 'MD-P02', 'MD-P03', 'MD-V01']
    elif family == 'coverage_gap':
        set_due(c, o, 35+i)
        o.update(coverage_status='absent_recorded', coverage_status_basis='Portal shows no active coverage and the beneficiary confirms a current gap.',
                 gap_addressable=True, pending_action='Resolve the pending renewal record and verify available coverage options.')
        m['policy_rule_refs'] += ['MD-R01']
    elif family == 'medication_access':
        set_due(c, o, 35+i)
        d = [0, 1, 3, 7, 8, 10, 14, 20, 25, 30][i]
        event = dict(kind='medication' if i % 2 == 0 else 'scheduled_care', date=iso(d),
            coverage_related=True, blocked=True,
            description='Beneficiary reports the provider cannot confirm coverage and cannot process the planned service under the current record.')
        o['access_events'] = [event]
        o['coverage_status_basis'] = 'Coverage is reported active, but the provider cannot confirm it for billing.'
        o['pending_action'] = 'Check the coverage record with the provider and resolve the reported billing barrier.'
        c['circumstances']['medication_access' if event['kind']=='medication' else 'care_access'] = f"{event['description']} Needed on {event['date']}."
        m['human_review_reasons'] = ['H05_ACCESS']
    elif family == 'reconsideration':
        c['workflow'].update(renewal_due_date=None, renewal_form_date='2026-08-15',
            eligibility_period_end='2026-10-31', termination_date='2026-11-01',
            termination_reason='procedural_nonreturn', reconsideration_received_date=iso(-1-i),
            renewal_returned_date=iso(-1-i), adverse_notice_date='2026-10-20',
            proposed_action_date='2026-11-01')
        c['verification']['items'][0].update(status='submitted_pending_review',
            submitted_date=iso(-1-i), due_date=None)
        o.update(active_deadline=None, coverage_status='interrupted_recorded',
            coverage_status_basis='Termination is recorded effective November 1; portal still shows no active coverage.',
            gap_addressable=True, pending_action='Process the returned renewal for procedural-termination reconsideration.', action_actor='worker')
        m['policy_rule_refs'] = ['MD-A01', 'MD-R03', 'MD-D01']
    elif family == 'threshold_boundary':
        size = 1 if i < 5 else 2
        amount = limits[str(size)]*100 + [-1, 0, 1, 40, 100][i % 5]
        if size == 2:
            add_spouse(c, rng, 0)
        c['income'].update(components=[component('SELF', amount)]+([component('SPOUSE', 0)] if size==2 else []), monthly_magi_cents=None,
            projected_annual_magi_cents=amount*12, budget_basis='unresolved_boundary')
        electronic(c)
        o['material_uncertainties'] = ['The reported income is near the published adult amount; precise threshold rounding has not been resolved.']
        o['pending_action'] = 'Confirm the applicable dollar boundary before completing the financial review.'
        o['action_actor'] = 'worker'
        m.update(policy_rule_refs=['MD-A01', 'MD-A02', 'MD-A03', 'MD-H01'],
                 policy_open_question_refs=['Q01'], human_review_reasons=['H01_POLICY'])
    elif family == 'variable_income':
        amount = rng.randrange(50000, 130001, 100)
        c['income'].update(components=[component('SELF', amount, 'self_employment')],
            monthly_magi_cents=None, projected_annual_magi_cents=rng.randrange(2400000, 3300001, 10000),
            budget_basis='undetermined', predictable_change='Seasonal work varies; current-month and annual projections differ.')
        c['verification']['items'][0].update(status='submitted_pending_review', submitted_date=iso(-3), due_date=None,
            requested_proof='Business records or an available income statement.')
        o['material_uncertainties'] = ['Current-month income and annual projection lead to different threshold comparisons; the applicable budget treatment needs confirmation.']
        o['pending_action'] = 'Resolve the budget method and review the supplied business records.'
        m.update(policy_rule_refs=['MD-A01', 'MD-I03', 'MD-I04', 'MD-R02'],
            policy_open_question_refs=['Q02'], human_review_reasons=['H01_POLICY'])
    elif family == 'income_conflict':
        set_due(c, o, 5 if i < 3 else 35)
        c['income']['monthly_magi_cents'] = None
        v = c['verification']['items'][0]
        reported = c['income']['components'][0]['amount_cents']
        v.update(electronic_result='incompatible', discrepancy=f'Current report is {reported} USD cents monthly; older electronic wages are 250000 USD cents monthly.',
            requested_proof='Explanation of the wage difference or permissible supporting evidence.')
        o['material_uncertainties'] = [v['discrepancy']]
        o['pending_action'] = 'Reconcile the income discrepancy without presuming misreporting.'
        m.update(policy_rule_refs=['MD-A01', 'MD-V01', 'MD-R02'], human_review_reasons=['H02_FACT_CONFLICT'])
    elif family in {'household_change', 'separate_return_spouse'}:
        add_spouse(c, rng, rng.randrange(20000, 70001, 100))
        c['household']['computed_size'] = None
        c['income']['monthly_magi_cents'] = None
        electronic(c)
        c['verification']['items'][0].update(status='partial_individual_verification',
            electronic_result='beneficiary_income_only')
        o['notes'].append('The electronic match covers beneficiary wages only; spouse income and the household update still need confirmation.')
        c['changes']['events'] = [dict(change_type='marriage', occurred_on=iso(-3-i), reported_on=None,
            prior_value='Single-person record', current_value='Married and living with spouse', evidence_ids=[])]
        o['change_action_pending'] = True
        if family == 'household_change':
            o['pending_action'] = 'Report the marriage and correct the household and income record.'
        else:
            c['household']['tax_filing_status'] = 'married_filing_separately'
            o['material_uncertainties'] = ['Old record excludes the co-resident spouse because separate tax returns were planned.']
            o['pending_action'] = 'Correct the household treatment of the co-resident spouse and reconcile both incomes.'
            m['human_review_reasons'] = ['H02_FACT_CONFLICT']
        m['policy_rule_refs'] = ['MD-A01', 'MD-H01', 'MD-I01', 'MD-R04', 'MD-R02']
    elif family in {'housing_barrier', 'language_barrier'}:
        set_due(c, o, 7 if i < 2 else 35+i)
        if family == 'housing_barrier':
            c['circumstances'].update(housing_instability=True,
                documentation_unavailable_reason='Staying temporarily with friends; no lease or utility bill in own name.',
                contact_barriers=['Mail does not reliably reach the beneficiary.'])
            v = c['verification']['items'][0]
            v.update(topic='residency', electronic_source='synthetic_residency_match', requested_proof='Residency evidence or an available permissible alternative.',
                attested_value='Living in Maryland and intending to stay.')
            o['completion_barriers'] = ['The requested residency evidence is unavailable and the notice was not received at the old address.']
            o['pending_action'] = 'Arrange reliable contact and consider alternative residency verification or assistance.'
            m['policy_rule_refs'] = ['MD-A01', 'MD-N01', 'MD-V02', 'MD-V03', 'MD-R02']
        else:
            c['circumstances']['contact_barriers'] = ['Written notice is not understood; interpreter assistance has not yet been provided.']
            o['completion_barriers'] = ['An unresolved language-access need is preventing a response to the verification notice.']
            o['pending_action'] = 'Provide accessible assistance to complete the requested verification.'
            m['policy_rule_refs'] = ['MD-A01', 'MD-P01', 'MD-V03', 'MD-R02']
        m['human_review_reasons'] = ['H06_ACCOMMODATION']
    elif family == 'unknown_deadline':
        c['workflow']['renewal_due_date'] = None
        c['verification']['items'][0]['due_date'] = None
        o['active_deadline'] = None
        o['material_uncertainties'] = ['The renewal deadline is missing from the available notice copy; current coverage is reported active.']
        o['pending_action'] = 'Obtain the complete notice, confirm the deadline and arrange the outstanding proof.'
        m.update(policy_open_question_refs=['Q04'], human_review_reasons=['H03_CLOCK', 'H07_LABEL_AMBIGUITY'])
    elif family == 'extended_deadline':
        set_due(c, o, 5)
        new = iso(35+i)
        o['confirmed_extension'] = dict(original_date=iso(5), extended_date=new,
            basis='Agency record confirms an individualized response extension.')
        o['active_deadline'] = dict(date=new, kind='renewal_extended_response', basis=o['confirmed_extension']['basis'])
        o['pending_action'] = 'Maintain the evidence follow-up using the confirmed extended response date.'
        c['verification']['items'][0].update(extended_due_date=new, extension_basis=o['confirmed_extension']['basis'])
        c['workflow']['delay_reason'] = o['confirmed_extension']['basis']
    elif family in {'electronic_match', 'ex_parte_question', 'income_components', 'zero_income'}:
        electronic(c)
        o['pending_action'] = 'Complete the remaining renewal record review using information already verified.'
        o['action_actor'] = 'worker'
        if family == 'ex_parte_question':
            c['workflow'].update(ex_parte_status='succeeded', renewal_due_date=None,
                eligibility_period_end=None, renewal_returned_date=None)
            o['active_deadline'] = None
            o['pending_action'] = 'Answer the beneficiary’s question about whether another pay record is needed after automatic renewal.'
            o['notes'].append('The agency confirms automatic renewal succeeded; no additional document is requested.')
            m['policy_rule_refs'] = ['MD-A01', 'MD-R01', 'MD-V01']
        elif family == 'income_components':
            amount = c['income']['monthly_magi_cents']
            # Receipt-month lump sums and educational-use grants remain explicit components.
            kind = ['gift', 'child_support', 'education_use_scholarship', 'receipt_month_lump_sum', 'gift'][i % 5]
            extra = rng.randrange(10000, 30001, 100)
            countable = kind == 'receipt_month_lump_sum'
            c['income']['components'].append(component('SELF', extra, kind, 'countable' if countable else 'excluded'))
            if countable:
                c['income']['monthly_magi_cents'] = amount+extra
                c['income']['projected_annual_magi_cents'] = amount*12+extra
            m['policy_rule_refs'] = ['MD-A01', 'MD-I01', 'MD-I02', 'MD-I03', 'MD-R02', 'MD-V01']
        elif family == 'zero_income':
            c['income'].update(components=[], monthly_magi_cents=0, projected_annual_magi_cents=0)
            c['verification']['items'][0].update(electronic_source=None, electronic_result='no_data',
                attested_value='No current income reported.', status='submitted_pending_review',
                requested_proof=None, submitted_date=iso(-2))
            o['pending_action'] = 'Review the submitted no-current-income affidavit and finish the renewal.'
            m['policy_rule_refs'] = ['MD-A01', 'MD-V03', 'MD-R02']
    elif family == 'status_opportunity':
        d = [0, 1, 7, 8, 10, 14, 20, 25, 29, 30][i]
        deadline = iso(d)
        received = (date.fromisoformat(deadline)-timedelta(days=90)).isoformat()
        c['verification'].update(reasonable_opportunity_notice_date=(date.fromisoformat(received)-timedelta(days=2)).isoformat(),
            reasonable_opportunity_received_date=received)
        v = c['verification']['items'][0]
        v.update(topic='citizenship' if i < 5 else 'immigration', electronic_source='synthetic_status_match', status='opportunity_pending',
            electronic_result='unable_to_verify', attested_value='US citizen declaration' if i < 5 else 'LPR declaration; waiting-period exception not yet confirmed',
            requested_proof='Citizenship or applicable immigration evidence; assistance requested.',
            notice_date=c['verification']['reasonable_opportunity_notice_date'], received_date=received,
            due_date=deadline, receipt_basis='Actual receipt recorded; no five-day presumption used.')
        if i >= 5:
            c['person'].update(citizenship_status='noncitizen', immigration_category='LPR',
                qualified_status_start_date='2024-01-01', waiting_period_exception='unknown_claimed_exception')
            o['material_uncertainties'] = ['The claimed waiting-period exception requires confirmation under the current rules; no substantive eligibility is asserted.']
            m['policy_open_question_refs'] = ['Q06']
            m['policy_rule_refs'] += ['MD-N02']
        o['active_deadline'] = dict(date=deadline, kind='verification_opportunity', basis='Recorded receipt plus 90-day opportunity window; no extension recorded.')
        o['pending_action'] = 'Resolve the outstanding status verification and confirm any applicable eligibility exception.'
        o['coverage_status_basis'] = 'Record reports current coverage while status verification is pending; the claimed eligibility exception still requires confirmation.'
        m['policy_rule_refs'] += ['MD-V04']
        m['human_review_reasons'] = ['H01_POLICY'] if i >= 5 else ['H06_ACCOMMODATION']
    if family in {'coverage_gap', 'medication_access', 'variable_income', 'income_conflict'}:
        days = 5 if family == 'income_conflict' and i < 3 else 20
        received = iso(days - 30)
        c['workflow'].update(kind='application', application_received_date=received,
            application_signed=True, receiving_agency='department_or_designee',
            renewal_due_date=None, renewal_form_date=None, eligibility_period_end=None,
            ex_parte_status='not_applicable')
        o['active_deadline'] = dict(date=iso(days), kind='application_processing',
            basis='Agency record: Department/designee other than local health department; 30-day processing target.')
        o['pending_since'] = received
        if family in {'variable_income', 'income_conflict'}:
            o['coverage_status'] = 'unknown'
            o['coverage_status_basis'] = 'Current coverage has not been confirmed; the beneficiary does not report a definite coverage gap.'
        o['pending_action'] = o['pending_action'].replace('renewal record', 'application record')
        for v in c['verification']['items']:
            if v['status'] == 'requested':
                v['due_date'] = iso(days)
        m['policy_rule_refs'] = [r for r in m['policy_rule_refs'] if r not in {'MD-R01', 'MD-R02'}]
        m['policy_rule_refs'] += ['MD-P01', 'MD-P02', 'MD-P03']
    return c, o, m


def add_spouse(c, rng, amount):
    c['household'].update(members=c['household']['members']+[member('SPOUSE', rng.randint(21, 64), 'spouse', False)],
        co_resident_spouse_id='SPOUSE', computed_size=2, tax_filing_status='married_filing_jointly',
        computation_basis='Self and co-resident spouse; no dependents reported.')
    if amount:
        c['income']['components'].append(component('SPOUSE', amount))
        c['income']['projected_annual_magi_cents'] = None


def annotate(c, o, m):
    """Apply the approved operational table to synthetic facts, never eligibility."""
    days = (date.fromisoformat(o['active_deadline']['date'])-AS_OF).days if o['active_deadline'] else None
    u, t, reasons = [], [], []
    if days is not None and days <= 7:
        u.append('U1'); reasons.append(f'The active {o["active_deadline"]["kind"]} date is {days} calendar days from observation; action remains pending.')
    if o['gap_addressable']:
        u.append('U2'); reasons.append('A current coverage gap is explicitly recorded and a coverage-related action remains pending.')
    for event in o['access_events']:
        d = (date.fromisoformat(event['date'])-AS_OF).days
        if event['blocked'] and event['coverage_related'] and d <= 7:
            u.append('U3'); reasons.append(f'A reported coverage-related {event["kind"]} barrier affects access in {d} days.')
        elif event['blocked'] and event['coverage_related'] and 8 <= d <= 30:
            t.append('T3'); reasons.append(f'A reported coverage-related access barrier affects access in {d} days.')
    if days is not None and 8 <= days <= 30:
        t.append('T1'); reasons.append(f'The active deadline is {days} calendar days away with unfinished work.')
    if o['material_uncertainties']:
        t.append('T2'); reasons.append('Material unresolved facts or policy interpretation block reliable completion.')
    if o['completion_barriers']:
        t.append('T3'); reasons.append('A documented assistance or evidence-availability barrier currently prevents completion.')
    if o['change_action_pending']:
        t.append('T4'); reasons.append('A reported household change still needs reporting or record correction.')
    priority, selected = ('P1_URGENT', u) if u else ('P2_PRIORITY', t) if t else ('P3_ROUTINE', ['R1'])
    if not reasons:
        reasons = ['Ordinary pending work has no supported urgent or priority trigger; sufficient time or completed verification is recorded.']
    return dict(provisional_priority=priority, criterion_ids=sorted(set(selected)),
        additional_lower_priority_criteria=sorted(set(t)) if u else [],
        rationale=' '.join(reasons), human_review_required=bool(m['human_review_reasons']),
        human_review_reasons=m['human_review_reasons'],
        alternative_priority='P1_URGENT' if m['scenario_family']=='unknown_deadline' else None,
        alternative_condition='Only if a complete notice establishes an active deadline within seven days or another urgent fact is confirmed.' if m['scenario_family']=='unknown_deadline' else None,
        policy_rule_refs=[dict(rule_id=r, version='1.0.0') for r in sorted(set(m['policy_rule_refs']))],
        policy_open_question_refs=m['policy_open_question_refs'], scenario_family=m['scenario_family'],
        eligibility_conclusion='not_determined', label_status='provisional_synthetic_not_independently_validated',
        independently_validated=False)


def money(cents):
    return f'${cents/100:,.2f}'


def render(c, o, variant):
    """Only structured facts reach this renderer; annotation objects are never accepted."""
    age = c['person']['age_years']
    opening = [f'A {age}-year-old Maryland resident in {o["locality"]} is working as a {o["occupation"]}.',
        f'The beneficiary lives in {o["locality"]}, Maryland, is {age}, and reports work as a {o["occupation"]}.',
        f'This case concerns a Maryland resident aged {age} in {o["locality"]}, reporting {o["occupation"]} work.'][variant % 3]
    if not c['income']['components']:
        opening = f'A {age}-year-old Maryland resident in {o["locality"]} reports no current earnings.'
    parts = [opening, f'The case is {"an application" if c["workflow"]["kind"] == "application" else "a renewal"}, observed on {c["as_of_date"]}.',
        'The beneficiary reports no pregnancy and no Medicare Part A or B.']
    h = c['household']
    if h['co_resident_spouse_id']:
        parts.append(f'A spouse lives with the beneficiary. Expected tax filing is {h["tax_filing_status"].replace("_", " ")}; no dependents are reported.')
    else:
        parts.append('The beneficiary expects to file a single tax return and reports no spouse or dependents.')
    for comp in c['income']['components']:
        who = 'The spouse' if comp['owner_person_id'].endswith('-S') else 'The beneficiary'
        parts.append(f'{who} reports {money(comp["amount_cents"])} in {comp["income_type"].replace("_", " ")} for {comp["period_start"]} through {comp["period_end"]} ({comp["gross_or_net"]}).')
    if c['income']['budget_basis']=='undetermined':
        parts.append(f'The annual income projection is {money(c["income"]["projected_annual_magi_cents"])}. {c["income"]["predictable_change"]}')
    if c['person']['citizenship_status']=='noncitizen':
        parts.append('The beneficiary reports LPR status beginning 2024-01-01 and claims a waiting-period exception that has not been confirmed.')
    else:
        parts.append('The beneficiary declares U.S. citizenship.')
    parts.append(o['coverage_status_basis'])
    w = c['workflow']
    if w['application_received_date']:
        parts.append(f'A signed application was received on {w["application_received_date"]}; receiving agency: {w["receiving_agency"].replace("_", " ")}. No decision or delay extension is recorded.')
    if w['renewal_form_date'] and w['renewal_due_date']:
        parts.append(f'The renewal form is dated {w["renewal_form_date"]}, with response due {w["renewal_due_date"]}.')
    if o['active_deadline']:
        parts.append(f'The current action date is {o["active_deadline"]["date"]}. {o["active_deadline"]["basis"]}')
    if o['confirmed_extension']:
        e=o['confirmed_extension']; parts.append(f'The original {e["original_date"]} date was replaced by a confirmed extension to {e["extended_date"]}.')
    if w['termination_date']:
        parts.append(f'A procedural nonreturn termination is recorded for {w["termination_date"]}, after notice dated {w["adverse_notice_date"]}. The renewal was returned on {w["renewal_returned_date"]} and awaits reconsideration.')
    for v in c['verification']['items']:
        parts.append(f'{v["topic"].capitalize()} verification: {v["electronic_result"].replace("_", " ")}; current evidence state: {v["status"].replace("_", " ")}.')
        if v.get('requested_proof'): parts.append(f'The request describes: {v["requested_proof"]}')
        if v.get('submitted_date'): parts.append(f'Evidence was submitted on {v["submitted_date"]}.')
        if v['status']=='opportunity_pending': parts.append(f'The verification notice was actually received on {v["received_date"]}; the opportunity end date is {v["due_date"]}.')
    for change in c['changes']['events']:
        parts.append(f'A {change["change_type"]} occurred on {change["occurred_on"]}; the record still contains {change["prior_value"].lower()}. Reporting or correction is not complete.')
    parts.extend(o['material_uncertainties']+o['completion_barriers']+o['notes'])
    for event in o['access_events']:
        parts.append(f'{event["description"]} The {event["kind"].replace("_", " ")} is needed on {event["date"]}.')
    if c['circumstances']['documentation_unavailable_reason']:
        parts.append(c['circumstances']['documentation_unavailable_reason'])
    parts.extend(c['circumstances']['contact_barriers'])
    parts.append(f'Pending action: {o["pending_action"]}')
    return ' '.join(parts)


def build(seed=DEFAULT_SEED):
    schema=json.loads((ROOT/'policy/synthetic_case.schema.json').read_text())
    catalog=json.loads((ROOT/'policy/maryland_magi_rules.json').read_text())
    rng=random.Random(seed)
    limits=catalog['threshold_tables'][0]['amounts_usd']
    bundles=[make_case(family, i, rng, schema, limits) for family in FAMILIES for i in range(10)]
    rng.shuffle(bundles)  # ID/order never reveals the scenario stratum.
    facts, narratives, annotations=[], [], []
    for n,(c,o,m) in enumerate(bundles,1):
        cid=f'MD-SYN-{n:04d}'
        c['case_id']=cid
        mapping={'SELF':f'{cid}-P', 'SPOUSE':f'{cid}-S'}
        c['person']['person_id']=mapping['SELF']
        for person in c['household']['members']: person['person_id']=mapping[person['person_id']]
        if c['household']['co_resident_spouse_id']: c['household']['co_resident_spouse_id']=mapping['SPOUSE']
        for comp in c['income']['components']: comp['owner_person_id']=mapping[comp['owner_person_id']]
        facts.append(dict(case_id=cid, record=c, operational_facts=o))
        narratives.append(dict(case_id=cid, narrative=render(c,o,rng.randrange(3))))
        annotations.append(dict(case_id=cid, rubric_version=VERSION, policy_catalog_version=VERSION, **annotate(c,o,m)))
    return facts,narratives,annotations


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rows))


def write_csv(path, fields, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)


def generate(output, seed=DEFAULT_SEED):
    output=Path(output)
    if output.exists() and any(output.iterdir()):
        raise FileExistsError('Output must be new or empty; existing human-review work will never be overwritten.')
    output.mkdir(parents=True,exist_ok=True)
    facts,narratives,annotations=build(seed)
    for name,rows in [('cases.jsonl',facts),('narratives.jsonl',narratives),('annotations.jsonl',annotations)]:
        write_jsonl(output/name,rows)
    order=list(narratives);random.Random(seed+1).shuffle(order)
    fields=['case_id','narrative','reviewer_id','priority_label','human_review_required','reason_codes','rationale','confidence','reviewed_at']
    for reviewer in ['a','b']:
        write_csv(output/f'human_review_{reviewer}.csv',fields,
            [dict.fromkeys(fields,'')|{'case_id':row['case_id'],'narrative':row['narrative']} for row in order])
    fields=['case_id','reviewer_a_label','reviewer_b_label','reviewer_a_review_flag','reviewer_b_review_flag',
            'disagreement_type','adjudicator_id','adjudicated_label','adjudicated_review_flag','resolution_rationale','resolved_at']
    write_csv(output/'disagreements.csv', fields, [dict.fromkeys(fields,'')|{'case_id':r['case_id']} for r in order])
    inputs=['policy/maryland_magi_rules.json','policy/synthetic_case.schema.json','rubric.md',
            'scripts/generate_maryland_dataset.py','scripts/validate_maryland_dataset.py']
    manifest=dict(dataset_version=VERSION,seed=seed,case_count=200,observation_date=AS_OF.isoformat(),
        policy_catalog_version=VERSION,rubric_version=VERSION,independently_validated=False,
        provenance='Entirely synthetic; no private beneficiary records, DB reads, provider calls or downloaded case data.',
        input_sha256={name:digest(ROOT/name) for name in inputs},
        output_sha256={p.name:digest(p) for p in sorted(output.iterdir()) if p.is_file()},
        generation_design='20 scenario families, 10 records each; shuffled IDs. Deliberately stratified, not population prevalence.',
        policy_assumptions=['Q01 rounding and Q02 budgeting unresolved; boundary/variable-income eligibility deliberately not determined.',
            'All observations fixed to 2026-11-15; future rules excluded.',
            'Individualized notice/extension facts are synthetic scenario inputs, not universal legal deadlines.',
            'Cases target adult-expansion work, age 21–64, nonpregnant, no Medicare; no full alternate-pathway algorithms.',
            'Income component countability is limited to supported examples; no full tax calculator.',
            'Status-opportunity cases do not certify otherwise-eligible status or resolve immigration exceptions.',
            'Operational labels generated from the user-approved rubric, not independent expert validation.',
            'Template narratives are stylistically repetitive and may make the benchmark easier than real casework.'])
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    from scripts.validate_maryland_dataset import validate
    report=validate(output)
    (output/'validation_report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,default=DEFAULT_SEED)
    p.add_argument('--output',type=Path,default=ROOT/'datasets/maryland_magi_adults/v0.1.0')
    args=p.parse_args()
    report=generate(args.output,args.seed)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=='__main__': main()
