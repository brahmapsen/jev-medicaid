"""Offline dataset validation only. No Jev, LLM, prediction or performance evaluation."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def require(ok,message):
    if not ok: raise ValueError(message)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def check_schema(value,schema,path='$'):
    """Validate the exact JSON Schema keyword subset used by the Stage 1A contract.

    This is not a general-purpose Draft 2020-12 implementation. Unknown assertion
    keywords fail rather than silently disabling checks if the contract changes.
    """
    known={'type','properties','required','additionalProperties','items','const','enum','minimum',
           'pattern','format','description','title','$schema','$id','$comment'}
    require(not(set(schema)-known),f'Unsupported schema keywords at {path}: {set(schema)-known}')
    if 'const' in schema: require(value==schema['const'] and type(value)==type(schema['const']),f'Const: {path}')
    if 'enum' in schema: require(value in schema['enum'],f'Enum: {path}')
    if 'type' in schema:
        allowed=schema['type'] if isinstance(schema['type'],list) else [schema['type']]
        actual='null' if value is None else 'boolean' if type(value)==bool else 'integer' if type(value)==int else 'string' if isinstance(value,str) else 'array' if isinstance(value,list) else 'object' if isinstance(value,dict) else 'unknown'
        require(actual in allowed,f'Type: {path} expected {allowed}, got {actual}')
    if value is None:return
    if isinstance(value,dict):
        require(set(schema.get('required',[]))<=value.keys(),f'Required: {path}')
        props=schema.get('properties',{})
        if schema.get('additionalProperties') is False:require(value.keys()<=props.keys(),f'Unknown field: {path}')
        for k,v in value.items():
            if k in props:check_schema(v,props[k],f'{path}.{k}')
    elif isinstance(value,list):
        for i,v in enumerate(value):check_schema(v,schema.get('items',{}),f'{path}[{i}]')
    elif isinstance(value,str):
        if 'pattern' in schema:require(re.search(schema['pattern'],value),f'Pattern: {path}')
        if schema.get('format')=='date':date.fromisoformat(value)
    elif type(value) in {int,float} and 'minimum' in schema:
        require(value>=schema['minimum'],f'Minimum: {path}')


def validate_case(f,a,n,schema,rule_versions,questions):
    cid=f['case_id']; c=f['record'];o=f['operational_facts']
    require(c['case_id']==cid==a['case_id']==n['case_id'],f'Join: {cid}')
    check_schema(c,schema)
    observed=date.fromisoformat(c['as_of_date'])
    require(observed==date(2026,11,15),f'Observation: {cid}')
    require(21<=c['person']['age_years']<=64 and c['person']['pregnant'] is False and c['person']['medicare_part_a_or_b'] is False,f'Scope: {cid}')
    require(o['pending_action'] and o['action_actor'],f'No pending action: {cid}')
    require(date.fromisoformat(o['pending_since'])<=observed,f'Future pending action: {cid}')
    members=c['household']['members'];pids={m['person_id'] for m in members}
    require(len(pids)==len(members) and c['person']['person_id'] in pids,f'Members: {cid}')
    if c['household']['computed_size'] is not None:
        require(c['household']['computed_size']==len(members),f'Household count: {cid}')
    if c['household']['co_resident_spouse_id']:
        require(c['household']['co_resident_spouse_id'] in pids,f'Spouse: {cid}')
    evidence={v['evidence_id'] for v in c['verification']['items']}
    for comp in c['income']['components']:
        require(comp['owner_person_id'] in pids and set(comp['evidence_ids'])<=evidence,f'Income provenance: {cid}')
        require(comp['period_start']<=comp['period_end'],f'Income period: {cid}')
    total=c['income']['monthly_magi_cents']
    if total is not None:
        expected=sum(comp['amount_cents'] for comp in c['income']['components'] if comp['countability']=='countable')
        require(total==expected,f'Countable income: {cid}')
    for v in c['verification']['items']:
        if v.get('received_date'):require(v['notice_date']<=v['received_date'],f'Notice order: {cid}')
        if v.get('submitted_date'):require(v['submitted_date']<=c['as_of_date'],f'Future submission: {cid}')
        if v.get('extended_due_date'):require(v['due_date']<v['extended_due_date'],f'Extension order: {cid}')
    w=c['workflow']
    if w['kind']=='application':
        require(w['application_signed'] and w['application_received_date']<=c['as_of_date'],f'Application: {cid}')
        d=o['active_deadline']
        require((date.fromisoformat(d['date'])-date.fromisoformat(w['application_received_date'])).days==30,f'Processing clock: {cid}')
    if w['termination_date']:
        require(w['adverse_notice_date']<w['termination_date']<=w['renewal_returned_date']<=c['as_of_date'],f'Reconsideration order: {cid}')
        require((date.fromisoformat(w['renewal_returned_date'])-date.fromisoformat(w['termination_date'])).days<=90,f'Reconsideration window: {cid}')
    if c['verification']['reasonable_opportunity_received_date']:
        v=c['verification']['items'][0]
        require((date.fromisoformat(v['due_date'])-date.fromisoformat(v['received_date'])).days==90,f'Opportunity clock: {cid}')
    # Independent structural checks of operational trigger evidence, not eligibility.
    d=o['active_deadline']; days=(date.fromisoformat(d['date'])-observed).days if d else None
    urgent=set();priority=set()
    if days is not None and days<=7:urgent.add('U1')
    if o['gap_addressable']:
        require(o['coverage_status'] in {'absent_recorded','interrupted_recorded'},f'Unsupported coverage gap: {cid}')
        urgent.add('U2')
    for e in o['access_events']:
        delta=(date.fromisoformat(e['date'])-observed).days
        if e['blocked'] and e['coverage_related']:
            if delta<=7:urgent.add('U3')
            elif delta<=30:priority.add('T3')
    if days is not None and 8<=days<=30:priority.add('T1')
    if o['material_uncertainties']:priority.add('T2')
    if o['completion_barriers']:priority.add('T3')
    if o['change_action_pending']:priority.add('T4')
    expected='P1_URGENT' if urgent else 'P2_PRIORITY' if priority else 'P3_ROUTINE'
    require(a['provisional_priority']==expected,f'Priority unsupported: {cid}')
    require(set(a['criterion_ids'])==(urgent or priority or {'R1'}),f'Criteria unsupported: {cid}')
    require(a['human_review_required']==bool(a['human_review_reasons']),f'Review flag: {cid}')
    require(a['eligibility_conclusion']=='not_determined' and a['independently_validated'] is False,f'Eligibility/validation claim: {cid}')
    require(set(a['policy_open_question_refs'])<=questions,f'Unknown question: {cid}')
    for ref in a['policy_rule_refs']:
        require((ref['rule_id'],ref['version']) in rule_versions,f'Unknown rule/version: {cid}')
        require(not ref['rule_id'].startswith('MD-F'),f'Future rule applied: {cid}')
    text=n['narrative']
    require(n.keys()=={'case_id','narrative'},f'Narrative export has metadata: {cid}')
    require(150<len(text)<8000,f'Narrative length: {cid}')
    forbidden=r'\b(?:P[123]_(?:URGENT|PRIORITY|ROUTINE)|MD-[A-Z]\d{2}|H0\d_[A-Z_]+|[UTR][1-4]|Q\d{2})\b|provisional_priority|scenario_family|labeling rationale'
    require(not re.search(forbidden,text),f'Narrative annotation leakage: {cid}')
    for comp in c['income']['components']:
        require(f'${comp["amount_cents"]/100:,.2f}' in text,f'Narrative omitted income: {cid}')
    if d:require(d['date'] in text,f'Narrative omitted deadline: {cid}')
    require(o['pending_action'] in text,f'Narrative omitted action: {cid}')


def validate(output,check_hashes=True):
    output=Path(output)
    manifest=json.loads((output/'manifest.json').read_text())
    schema=json.loads((ROOT/'policy/synthetic_case.schema.json').read_text())
    catalog=json.loads((ROOT/'policy/maryland_magi_rules.json').read_text())
    if check_hashes:
        for path,expected in manifest['input_sha256'].items():
            require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,f'Input changed: {path}')
        for name,expected in manifest['output_sha256'].items():
            require(hashlib.sha256((output/name).read_bytes()).hexdigest()==expected,f'Output changed: {name}')
    facts=rows(output/'cases.jsonl');ns=rows(output/'narratives.jsonl');ans=rows(output/'annotations.jsonl')
    require(len(facts)==len(ns)==len(ans)==200,'Expected 200 joined rows')
    ids=[f['case_id'] for f in facts]
    require(len(set(ids))==200 and set(ids)=={f'MD-SYN-{i:04d}' for i in range(1,201)},'Case IDs')
    require([n['case_id'] for n in ns]==ids==[a['case_id'] for a in ans],'Export order/join')
    require(len({n['narrative'] for n in ns})==200,'Duplicate narratives')
    rv={(r['rule_id'],r['version']) for r in catalog['rules']}
    qs={q['id'] for q in catalog['open_questions']}
    for f,a,n in zip(facts,ans,ns):validate_case(f,a,n,schema,rv,qs)
    for name in ['human_review_a.csv','human_review_b.csv']:
        with (output/name).open(newline='') as file: review=list(csv.DictReader(file))
        require(len(review)==200 and {r['case_id'] for r in review}==set(ids),f'Review joins: {name}')
        lookup={n['case_id']:n['narrative'] for n in ns}
        for r in review:
            require(r['narrative']==lookup[r['case_id']],f'Review narrative: {name}')
            require(all(v=='' for k,v in r.items() if k not in {'case_id','narrative'}),f'Review template not blank: {name}')
            require(not any(k in r for k in ['provisional_priority','scenario_family','policy_rule_refs']),f'Blind review leaked metadata: {name}')
    with (output/'disagreements.csv').open(newline='') as file:dr=list(csv.DictReader(file))
    require(len(dr)==200 and {r['case_id'] for r in dr}==set(ids),'Disagreement joins')
    require(all(all(v=='' for k,v in r.items() if k!='case_id') for r in dr),'Disagreement template not blank')
    counts=Counter(ref['rule_id'] for a in ans for ref in a['policy_rule_refs'])
    covered=set(counts); future={r['rule_id'] for r in catalog['rules'] if r['rule_type']=='future'}
    return dict(status='passed',case_count=200,seed=manifest['seed'],observation_date=manifest['observation_date'],
        priority_distribution=dict(sorted(Counter(a['provisional_priority'] for a in ans).items())),
        workflow_distribution=dict(sorted(Counter(f['record']['workflow']['kind'] for f in facts).items())),
        scenario_distribution=dict(sorted(Counter(a['scenario_family'] for a in ans).items())),
        human_review_required=sum(a['human_review_required'] for a in ans),
        human_review_reason_counts=dict(sorted(Counter(r for a in ans for r in a['human_review_reasons']).items())),
        policy_rule_reference_counts=dict(sorted(counts.items())),policy_rules_referenced=len(covered),
        policy_catalog_rule_count=len(catalog['rules']),future_rules_excluded=sorted(future),
        current_rules_not_referenced=sorted({r['rule_id'] for r in catalog['rules']}-future-covered),
        policy_open_question_counts=dict(sorted(Counter(q for a in ans for q in a['policy_open_question_refs']).items())),
        independently_validated=False,eligibility_decisions=0,provider_calls=0,
        checks=['200 unique joined records and narratives','Current schema keyword subset, types, dates and required fields',
            'Household/income/evidence consistency','Separate processing, verification, renewal and reconsideration clocks',
            'Operational rubric trigger evidence','No future policy activation or eligibility conclusions',
            'Narrative annotation leakage and salient fact preservation','Blank independent review/disagreement templates',
            'SHA-256 input and output integrity'],
        limitations=manifest['policy_assumptions'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path,nargs='?',default=ROOT/'datasets/maryland_magi_adults/v0.1.0')
    args=p.parse_args();print(json.dumps(validate(args.output),indent=2,sort_keys=True))


if __name__=='__main__':main()
