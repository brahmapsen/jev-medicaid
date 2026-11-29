from datetime import date
import pytest
from pydantic import ValidationError
from app.db.seed import demo_rules
from app.schemas.rules import All, Any, Leaf, Rule
from app.services.rules_engine import evaluate_condition, evaluate_rules

REF=date(2026,11,4)


@pytest.mark.parametrize('operator,value,fact,expected',[
    ('eq',2,2,True),('ne',2,3,True),('lt',3,2,True),('lte',2,2,True),('gt',1,2,True),('gte',2,2,True),('in',[1,2],2,True),('missing',None,None,True),('missing',None,0,False),('eq',0,None,None),('eq',0,False,None),('gt',1,'invalid',None),('eq',2,0,False)])
def test_operators(operator,value,fact,expected):
    leaf=Leaf(fact='missingDocumentCount',operator=operator,value=value)
    result=evaluate_condition(leaf,{'missingDocumentCount':fact},REF)
    assert result[0] is expected


@pytest.mark.parametrize('offset,expected', [(-1,False),(0,True),(7,True),(8,False),(30,False)])
def test_deadline_boundaries(offset,expected):
    from datetime import timedelta
    rule=demo_rules()[1]
    facts={'renewalDueDate':(REF+timedelta(days=offset)).isoformat(),'renewalComplete':False}
    assert evaluate_condition(rule.condition,facts,REF)[0] is expected


def test_missing_and_compound_three_valued_logic():
    unknown=Leaf(fact='incomeChanged',operator='eq',value=True)
    true=Leaf(fact='missingDocumentCount',operator='gt',value=0)
    false=Leaf(fact='missingDocumentCount',operator='eq',value=0)
    facts={'missingDocumentCount':1}
    for condition,expected in [(All(all=[unknown,true]),None),(All(all=[unknown,false]),False),(Any(any=[unknown,true]),True),(Any(any=[unknown,false]),None)]:
        result=evaluate_condition(condition,facts,REF)
        assert result[0] is expected
        assert 'incomeChanged' in result[2]


def test_approval_effective_date_and_scope():
    rule=demo_rules()[0]
    for update in [{'status':'draft'},{'status':'needs_review'},{'status':'rejected'},{'effective_date':date(2030,1,1)},{'jurisdiction':'OTHER'},{'program':'OTHER'}]:
        modified=rule.model_copy(update=update)
        assert evaluate_rules([modified],{},REF,'DEMO','Medicaid renewal demo') == []
    result=evaluate_rules([rule],{},REF,'DEMO','Medicaid renewal demo')[0]
    assert result.status=='insufficient_data'
    assert result.source_document_id and result.source_passage and result.version==1


@pytest.mark.parametrize('condition',[
    {'fact':'__import__','operator':'eq','value':True},
    {'fact':'incomeChanged','operator':'execute','value':'x'},
    {'fact':'incomeChanged','operator':'gt','value':True},
    {'fact':'missingDocumentCount','operator':'in','value':'123'},
    {'fact':'renewalDueDate','operator':'days_until','value':7},
    {'fact':'missingDocumentCount','operator':'missing','value':True},
    {'fact':'renewalDueDate','operator':'eq','value':'not-a-date'},
])
def test_invalid_conditions_rejected(condition):
    with pytest.raises(ValidationError): Rule.model_validate({**demo_rules()[0].model_dump(),'condition':condition})


def test_date_comparison_and_invalid_fact():
    condition=Leaf(fact='renewalDueDate',operator='lte',value='2026-11-04')
    assert evaluate_condition(condition,{'renewalDueDate':'2026-11-04'},REF)[0] is True
    assert evaluate_condition(condition,{'renewalDueDate':'bad'},REF)[0] is None
