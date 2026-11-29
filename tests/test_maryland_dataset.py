"""Data integrity and mutation tests; no provider calls or database required."""
import copy
import json
from pathlib import Path

import pytest

from scripts.generate_maryland_dataset import build, generate, render, ROOT
from scripts.validate_maryland_dataset import check_schema, validate, validate_case


@pytest.fixture(scope='module')
def bundle():
    return build()


def test_fixed_seed_and_changed_seed(bundle):
    assert build() == bundle
    other = build(20261116)
    assert other != bundle
    assert len(other[0]) == 200


def test_complete_export_is_byte_reproducible(tmp_path):
    a,b=tmp_path/'a',tmp_path/'b'
    report=generate(a)
    generate(b)
    assert {p.name:p.read_bytes() for p in a.iterdir()} == {p.name:p.read_bytes() for p in b.iterdir()}
    assert report['workflow_distribution']=={'application':50,'renewal':150}
    assert sum(report['priority_distribution'].values())==200
    assert report['independently_validated'] is False


def test_regeneration_cannot_overwrite_review_work(tmp_path):
    target=tmp_path/'review';target.mkdir()
    (target/'human_review_a.csv').write_text('independent reviewer work')
    with pytest.raises(FileExistsError):generate(target)
    assert (target/'human_review_a.csv').read_text()=='independent reviewer work'


def test_hash_detects_narrative_tampering(tmp_path):
    generate(tmp_path/'data')
    file=tmp_path/'data/narratives.jsonl'
    file.write_text(file.read_text()+'\n')
    with pytest.raises(ValueError,match='Output changed'):validate(tmp_path/'data')


def case_check(f,a,n):
    schema=json.loads((ROOT/'policy/synthetic_case.schema.json').read_text())
    cat=json.loads((ROOT/'policy/maryland_magi_rules.json').read_text())
    validate_case(f,a,n,schema,{(r['rule_id'],r['version']) for r in cat['rules']},{q['id'] for q in cat['open_questions']})


def select(bundle,family):
    fs,ns,ans=copy.deepcopy(bundle)
    i=next(i for i,a in enumerate(ans) if a['scenario_family']==family)
    return fs[i],ans[i],ns[i]


@pytest.mark.parametrize('mutation', ['priority','income','household','leak','future','submission','gap','schema'])
def test_invalid_records_are_rejected(bundle,mutation):
    f,a,n=select(bundle,'electronic_match')
    if mutation=='priority':a['provisional_priority']='P1_URGENT'
    if mutation=='income':f['record']['income']['monthly_magi_cents']+=1
    if mutation=='household':f['record']['household']['computed_size']=2
    if mutation=='leak':n['narrative']+=' P3_ROUTINE'
    if mutation=='future':a['policy_rule_refs'].append({'rule_id':'MD-F01','version':'1.0.0'})
    if mutation=='submission':f['record']['verification']['items'][0]['submitted_date']='2026-12-01'
    if mutation=='gap':f['operational_facts']['gap_addressable']=True
    if mutation=='schema':f['record']['person']['age_years']=True
    with pytest.raises(ValueError):case_check(f,a,n)


def test_deadline_boundaries_are_inclusive(bundle):
    facts,_,_=bundle
    f=next(f for f in facts if f['operational_facts']['active_deadline'] and f['operational_facts']['active_deadline']['date']=='2026-11-22')
    from scripts.generate_maryland_dataset import annotate
    meta={'human_review_reasons':[],'scenario_family':'test','policy_rule_refs':[], 'policy_open_question_refs':[]}
    c,o=copy.deepcopy(f['record']),copy.deepcopy(f['operational_facts'])
    o.update(material_uncertainties=[],completion_barriers=[],access_events=[],gap_addressable=False,change_action_pending=False)
    for day,label in [('2026-11-22','P1_URGENT'),('2026-11-23','P2_PRIORITY'),('2026-12-15','P2_PRIORITY'),('2026-12-16','P3_ROUTINE')]:
        o['active_deadline']['date']=day
        assert annotate(c,o,meta)['provisional_priority']==label


def test_confirmed_extension_replaces_old_clock(bundle):
    f,a,n=select(bundle,'extended_deadline')
    assert f['record']['workflow']['renewal_due_date']=='2026-11-20'
    assert f['operational_facts']['active_deadline']['date']>'2026-12-15'
    assert a['provisional_priority']=='P3_ROUTINE'
    case_check(f,a,n)


def test_uncertainty_does_not_become_zero_or_eligibility(bundle):
    fs,_,ans=bundle
    for f,a in zip(fs,ans):
        if a['scenario_family'] in {'threshold_boundary','variable_income','income_conflict','household_change','separate_return_spouse'}:
            assert f['record']['income']['monthly_magi_cents'] is None
        assert a['eligibility_conclusion']=='not_determined'


def test_renderer_accepts_facts_without_annotations(bundle):
    f,a,n=select(bundle,'threshold_boundary')
    assert 'P2_PRIORITY' not in render(f['record'],f['operational_facts'],0)
    a['rationale']='PRIVATE ANNOTATION DO NOT EXPORT'
    assert a['rationale'] not in render(f['record'],f['operational_facts'],0)


def test_unknown_schema_assertion_fails_closed():
    with pytest.raises(ValueError,match='Unsupported schema'):
        check_schema('x',{'type':'string','minLength':5})
