from copy import deepcopy
import json
from pathlib import Path
from datetime import date
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func,select
from sqlalchemy.orm import Session
from app.main import create_app
from app.db.models import Assessment,CaseEvent,PolicyDocument,RuleVersion
from app.services.case_assessment import find_case
from app.services.policy_extractor import PolicyExtractor
from app.services.explanations import GroundedExplainer
from langchain_core.runnables import RunnableLambda

SAMPLE=Path(__file__).resolve().parents[1]/'app/data/sample_policies/fictional_renewal_policy.txt'
ADMIN={'X-Admin-Key':'stage2-test-admin'}
CASE_TRACE=['load_case','evaluate_approved_rules','classify_evidence_with_jev','generate_recommended_actions','save_assessment']
POLICY_TRACE=['extract_document_text','extract_candidate_rules','validate_schema','queue_for_human_review']


@pytest.fixture
def api3(database):
    settings,engine=database
    settings=settings.model_copy(update={'jev_mode':'deterministic_mock','openai_mode':'deterministic_mock'})
    with TestClient(create_app(settings)) as client: yield client,engine


def upload(client,content=None):
    response=client.post('/api/v1/policies/upload',files={'file':('fictional.txt',content or SAMPLE.read_bytes(),'text/plain')},data={'title':'Fictional test policy','fictional':'true'},headers=ADMIN)
    assert response.status_code==201,response.text
    return response.json()


def approve(client,rule_id,version=1):
    return client.post(f'/api/v1/rules/{rule_id}/approve',headers=ADMIN,json={'version':version,'reviewer':'Fictional caseworker','reviewNote':'Reviewed the exact fictional source and supported condition.'})


def test_policy_graph_queue_approval_and_effect_on_case(api3):
    client,engine=api3
    before=client.post('/api/v1/cases/CASE-001/assess').json()
    policy=upload(client)
    assert policy['details']['workflowTrace']==POLICY_TRACE
    assert policy['details']['extractionStatus']=='deterministic_mock'
    assert set(policy['details']['intermediateResults'])==set(POLICY_TRACE[:-1])
    assert sorted(c['status'] for c in policy['candidates'])==['draft','needs_review']
    rule=next(c for c in policy['candidates'] if c['status']=='draft')
    uncertain=next(c for c in policy['candidates'] if c['status']=='needs_review')
    unapproved=client.post('/api/v1/cases/CASE-001/assess').json()
    assert unapproved['riskFlags']==before['riskFlags']
    assert approve(client,uncertain['ruleId']).status_code==409
    response=approve(client,rule['ruleId'])
    assert response.status_code==200,response.text
    assert response.json()['reviewer']=='Fictional caseworker'
    after=client.post('/api/v1/cases/CASE-001/assess').json()
    assert 'enhanced_demo_follow_up' in after['riskFlags'] and after['priority']==before['priority']
    matched=next(r for r in after['ruleResults'] if r['ruleId']==rule['ruleId'])
    assert matched['sourceDocumentId']==policy['id'] and matched['sourcePassage']==rule['sourcePassage']
    assert after['workflowTrace']==CASE_TRACE
    history=client.get('/api/v1/cases/CASE-001/assessments').json()
    assert next(a for a in history if a['id']==before['id'])['riskFlags']==before['riskFlags']
    assert client.get('/api/v1/rules?status=approved').status_code==200
    assert client.get(f"/api/v1/policies/{policy['id']}").json()['candidates']
    with Session(engine) as db:
        assert any(e.payload.get('action')=='rule_approved' for e in db.scalars(select(CaseEvent).where(CaseEvent.kind=='audit')))


def test_document_unrelated_classification_and_workflow(api3):
    client,engine=api3
    response=client.post('/api/v1/documents/CASE-005-DOC-1/classify',headers=ADMIN,json={'fictional':True,'task':'evidence_sufficiency','text':'Fictional recipe for tomato soup, 2 cups of water.'})
    assert response.status_code==200,response.text
    classification=response.json()
    assert classification['status']=='deterministic_mock' and classification['label']=='Unrelated'
    assert classification['humanReviewRequired'] and classification['confidence'] is None
    result=client.post('/api/v1/cases/CASE-005/assess').json()
    assert result['workflowTrace']==CASE_TRACE
    unrelated=next(c for c in result['classifications'] if c['task']=='evidence_sufficiency' and c['documentId']=='CASE-005-DOC-1')
    assert unrelated['label']=='Unrelated'
    assert any(r['action']=='Human review of evidence required' for r in result['operationalRecommendations'])
    # AI classification does not change document status or deterministic missing-document facts.
    case=client.get('/api/v1/cases/CASE-005').json()
    assert case['documentationRequirements'][0]['status']=='Submitted'
    assert result['inputFacts']['missingDocumentCount']==0 and result['priority']=='Low'
    assert 'documentEvidence' not in case
    assert set(result['intermediateResults'])==set(CASE_TRACE[:-1])
    assert result['intermediateResults']['load_case']['documentEvidence']['CASE-005-DOC-1']['source']=='explicit_fictional_description'
    persisted=client.get('/api/v1/cases/CASE-005/assessments').json()[0]
    assert persisted==result


def test_provider_failures_retain_deterministic_workflow(api):
    client,engine=api
    before=client.post('/api/v1/cases/CASE-001/assess').json()
    from app.core.config import Settings
    from app.services.jev_classifier import JevClassifier
    settings=Settings(_env_file=None,jev_mode='live',typesafe_api_key='fake',openai_mode='live',openai_api_key='fake')
    def failure(**kwargs): raise RuntimeError('private provider information')
    client.app.state.classifier=JevClassifier(settings,client_factory=failure)
    client.app.state.explainer=GroundedExplainer(settings,model_factory=failure)
    result=client.post('/api/v1/cases/CASE-001/assess').json()
    assert result['riskFlags']==before['riskFlags'] and result['priority']==before['priority']
    assert result['classifications'][0]['status']=='not_evaluated'
    assert result['explanationSource']=='deterministic' and result['explanationGeneration']['status']=='failed'
    assert 'private provider information' not in json.dumps(result)


def test_explainer_cannot_override_rule_results(api3):
    client,engine=api3
    class MaliciousExplainer:
        def generate(self,result):
            result.priority='Low'
            return 'Invented eligibility claim','deterministic',{}
    client.app.state.explainer=MaliciousExplainer()
    with pytest.raises(RuntimeError,match='override deterministic'):
        client.post('/api/v1/cases/CASE-001/assess')
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Assessment))==0


def test_explanation_grounding_and_fallback(api):
    client,_=api
    from app.core.config import Settings
    settings=Settings(_env_file=None,openai_mode='live',openai_api_key='test-key')
    class Model:
        plan={'ruleIds':['DEMO-DUE-7'],'factKeys':['renewalDueDate']}
        def __init__(self,**kwargs): pass
        def with_structured_output(self,*args,**kwargs): return RunnableLambda(lambda _:self.plan)
    client.app.state.explainer=GroundedExplainer(settings,model_factory=Model)
    result=client.post('/api/v1/cases/CASE-001/assess').json()
    assert result['explanationSource']=='openai_grounded_template'
    assert 'DEMO-DUE-7' in result['explanation'] and '2026-11-09' in result['explanation']
    Model.plan={'ruleIds':['invented-rule'],'factKeys':['incomeCurrent']}
    result=client.post('/api/v1/cases/CASE-001/assess').json()
    assert result['explanationSource']=='deterministic'
    assert result['explanationGeneration']['status']=='failed'
    assert 'invented-rule' not in result['explanation']


def test_review_auth_and_upload_validation(api3):
    client,engine=api3
    assert client.post('/api/v1/policies/upload',files={'file':('x.txt',b'fictional','text/plain')},data={'title':'x','fictional':'true'}).status_code==401
    assert client.post('/api/v1/policies/upload',files={'file':('x.pdf',b'not pdf','application/pdf')},data={'title':'x','fictional':'true'},headers=ADMIN).status_code==415
    assert client.post('/api/v1/policies/upload',files={'file':('x.txt',b'fictional','text/plain')},data={'title':'x','fictional':'false'},headers=ADMIN).status_code==422
    assert client.post('/api/v1/classifications',json={'fictional':True,'task':'document_type','text':'income'}).status_code==401
    assert client.post('/api/v1/classifications',headers=ADMIN,json={'fictional':False,'task':'document_type','text':'income'}).status_code==422
    assert client.post('/api/v1/classifications',headers=ADMIN,json={'fictional':True,'task':'follow_up'}).status_code==422
    follow=client.post('/api/v1/classifications',headers=ADMIN,json={'fictional':True,'task':'follow_up','caseId':'CASE-001'})
    assert follow.status_code==200 and follow.json()['label']=='Request missing documents'
    assert client.post('/api/v1/documents/CASE-001-DOC-1/classify',headers=ADMIN,json={'fictional':True}).status_code==404
    policy=upload(client)
    rule=next(c for c in policy['candidates'] if c['status']=='draft')
    assert client.post(f"/api/v1/rules/{rule['ruleId']}/approve",json={'version':1,'reviewer':'x','reviewNote':'x'}).status_code==401
    with Session(engine) as db: assert db.scalar(select(func.count()).select_from(PolicyDocument))==2


def test_rejection_versions_and_immutable_history(api3):
    client,_=api3
    policy=upload(client); draft=next(c for c in policy['candidates'] if c['status']=='draft')
    rule_id=draft['ruleId'];assert approve(client,rule_id).status_code==200
    old=client.post('/api/v1/cases/CASE-001/assess').json()
    proposal={
        'name':draft['name'],'description':draft['description'],'sourcePage':draft['sourcePage'],'sourceSection':draft['sourceSection'],'sourcePassage':draft['sourcePassage'],
        'effectiveDate':draft['effectiveDate'],'conditionJson':json.dumps(draft['condition']),'resultingFlag':draft['resultingFlag'],'recommendedAction':draft['recommendedAction'],'needsReview':False,'reviewReason':None}
    body={'baseVersion':1,'reviewer':'Reviewer','reviewNote':'Source rechecked','candidate':proposal}
    created=client.post(f'/api/v1/rules/{rule_id}/versions',headers=ADMIN,json=body)
    assert created.status_code==201 and created.json()['status']=='draft'
    assert client.post(f'/api/v1/rules/{rule_id}/versions',headers=ADMIN,json=body).status_code==409
    assert approve(client,rule_id,2).status_code==200
    versions=client.get(f'/api/v1/rules/{rule_id}').json()['versions']
    assert [r['status'] for r in versions]==['superseded','approved']
    new=client.post('/api/v1/cases/CASE-001/assess').json()
    assert next(r for r in new['ruleResults'] if r['ruleId']==rule_id)['version']==2
    assert next(r for r in old['ruleResults'] if r['ruleId']==rule_id)['version']==1
    ambiguous=next(c for c in policy['candidates'] if c['status']=='needs_review')
    rejected=client.post(f"/api/v1/rules/{ambiguous['ruleId']}/reject",headers=ADMIN,json={'version':1,'reviewer':'Reviewer','reviewNote':'Ambiguous source has no usable requirements'})
    assert rejected.status_code==200 and rejected.json()['status']=='rejected'
    assert approve(client,ambiguous['ruleId']).status_code==409


def test_disabled_extraction_stores_document_without_candidates(api):
    client,_=api
    policy=upload(client)
    assert policy['details']['extractionStatus']=='not_evaluated' and policy['candidates']==[]
    assert policy['details']['workflowTrace']==POLICY_TRACE


def test_live_assessment_requires_admin_even_when_provider_key_missing(database):
    settings,_=database
    settings=settings.model_copy(update={'jev_mode':'live'})
    with TestClient(create_app(settings)) as client:
        assert client.post('/api/v1/cases/CASE-001/assess').status_code==401
        response=client.post('/api/v1/cases/CASE-001/assess',headers=ADMIN)
        assert response.status_code==201
        assert response.json()['classifications'][0]['status']=='not_evaluated'


def test_future_rules_cannot_replace_current_rules_before_effective_date(api3):
    client,_=api3
    future=SAMPLE.read_bytes().replace(b'2026-01-01',b'2028-01-01')
    # Use a mocked structured provider to extract the future date exactly, rather than the sample fixture's fixed date.
    from app.schemas.policies import CandidateProposal
    from app.services.policy_extractor import SAMPLE_PASSAGE
    proposal=CandidateProposal(name='Future fictional rule',description='Future activation test',source_page=1,source_section='Enhanced follow-up',source_passage=SAMPLE_PASSAGE,effective_date='2028-01-01',
        condition_json=json.dumps({'all':[{'fact':'renewalDueDate','operator':'days_until','comparison':'gte','value':0},{'fact':'renewalDueDate','operator':'days_until','comparison':'lte','value':10}]}),resulting_flag='enhanced_demo_follow_up',recommended_action='Contact the fictional beneficiary.',needs_review=False,review_reason=None)
    from app.schemas.policies import ExtractionResult
    from datetime import datetime,timezone
    class Extractor:
        def extract(self,pages): return ExtractionResult(status='evaluated',model_id='mocked-provider',evaluated_at=datetime.now(timezone.utc),proposals=[proposal])
    client.app.state.policy_extractor=Extractor()
    policy=upload(client,future)
    candidate=policy['candidates'][0]
    assert candidate['status']=='draft'
    response=approve(client,candidate['ruleId'])
    assert response.status_code==409 and response.json()['detail']['code']=='future_activation_unsupported'
    assert 'enhanced_demo_follow_up' not in client.post('/api/v1/cases/CASE-001/assess').json()['riskFlags']


def test_failed_extraction_retains_source_and_explicit_failure(api):
    client,_=api
    from app.schemas.policies import ExtractionResult
    from datetime import datetime,timezone
    class Extractor:
        def extract(self,pages): return ExtractionResult(status='failed',evaluated_at=datetime.now(timezone.utc),reason='Mocked provider unavailable')
    client.app.state.policy_extractor=Extractor()
    policy=upload(client)
    assert policy['details']['extractionStatus']=='failed' and policy['candidates']==[]
    assert policy['pages'][0]['text'].startswith('FICTIONAL POLICY')
    assert policy['details']['workflowTrace'][-1]=='queue_for_human_review'


def test_read_projections_do_not_call_models(api3):
    client,_=api3
    class MustNotBeCalled:
        def classify(self,*args,**kwargs): raise AssertionError('Read route invoked an AI provider')
        def generate(self,*args,**kwargs): raise AssertionError('Read route invoked an explanation model')
    client.app.state.classifier=MustNotBeCalled()
    client.app.state.explainer=MustNotBeCalled()
    assert client.get('/api/v1/worklist').status_code==200
    assert client.get('/api/v1/dashboard/summary').status_code==200
    assert client.post('/api/v1/rules/evaluate',json={'caseId':'CASE-001'}).status_code==200
