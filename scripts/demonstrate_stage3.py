"""Independent components and combined workflows, with explicit mock/live provenance.

Full demos use only a newly created schema in a local TEST_DATABASE_URL and remove it afterward.
The --approve-demo-rule flag explicitly simulates a reviewer for the fixed fictional sample.
"""
from contextlib import contextmanager
import argparse
import json
import os
from pathlib import Path
from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.db.seed import seed_database
from app.db.session import make_engine
from app.main import create_app
from app.services.jev_classifier import JevClassifier
from app.services.policy_extractor import PolicyExtractor,extract_document_text,validate_candidate,SAMPLE_PASSAGE
from scripts.migrate_database import migrate

SAMPLE=Path(__file__).resolve().parents[1]/'app/data/sample_policies/fictional_renewal_policy.txt'


def independent_jev(settings):
    classifier=JevClassifier(settings)
    results=[
        classifier.classify('document_type',text='FICTIONAL pay stub: gross monthly wages 1800 dollars.'),
        classifier.classify('follow_up',facts={'missingDocumentCount':1,'pendingFollowUpCount':1,'renewalDueDate':'2026-11-09'},risk_flags=['deadline_7_days','missing_documents']),
        classifier.classify('evidence_sufficiency',text='FICTIONAL recipe for soup: 2 cups water, tomatoes.',requested_evidence='Income verification'),
    ]
    return [r.model_dump(mode='json',by_alias=True) for r in results]


def independent_policy(settings):
    pages=extract_document_text(SAMPLE.read_bytes(),'fictional.txt','text/plain',settings)
    result=PolicyExtractor(settings).extract(pages)
    candidates=[validate_candidate(proposal,pages,'independent-sample',extraction_status=result.status,extraction_model=result.model_id).model_dump(mode='json',by_alias=True) for proposal in result.proposals]
    return {'extraction':result.model_dump(mode='json',by_alias=True),'validatedCandidates':candidates}


def known_sample_rule(candidate):
    if candidate['status']!='draft' or candidate['sourcePassage']!=SAMPLE_PASSAGE or candidate['effectiveDate']!='2026-01-01' or candidate['resultingFlag']!='enhanced_demo_follow_up':
        return False
    # Limit scripted review to precisely the known sample, never arbitrary model-derived policy.
    condition=candidate['condition']
    if set(condition)!={'all'}: return False
    leaves=condition['all']
    actual=sorted((leaf.get('fact'),leaf.get('operator'),leaf.get('comparison'),leaf.get('value')) for leaf in leaves)
    return actual==[('renewalDueDate','days_until','gte',0),('renewalDueDate','days_until','lte',10)]


@contextmanager
def temporary_demo_client(settings):
    url=os.environ.get('TEST_DATABASE_URL')
    if not url: raise RuntimeError('Set TEST_DATABASE_URL to the isolated local PostgreSQL test instance for combined demonstrations.')
    if make_url(url).host not in {None,'localhost','127.0.0.1','::1'}:
        raise RuntimeError('This demo script uses local test databases only; it will not contact a remote/shared database.')
    from pydantic import SecretStr
    settings=settings.model_copy(update={'database_url':SecretStr(url),'migration_database_url':SecretStr(url),'db_schema':'coveragesignal_stage3_demo_'+uuid4().hex,'admin_api_key':SecretStr('ephemeral-stage3-demo-admin')})
    headers={'X-Admin-Key':'ephemeral-stage3-demo-admin'}
    migrate(settings)
    engine=make_engine(settings)
    try:
        with Session(engine) as session,session.begin(): seed_database(session,settings.demo_reference_date)
        with TestClient(create_app(settings)) as client:
            yield client,headers
    finally:
        with engine.begin() as connection:
            quoted=engine.dialect.identifier_preparer.quote_schema(settings.db_schema)
            connection.execute(text(f'DROP SCHEMA {quoted} CASCADE'))
        engine.dispose()


def call_json(client,headers,method,path,**kwargs):
    response=client.request(method,path,headers=headers,**kwargs)
    if response.status_code>=400: raise RuntimeError(f'Demo request failed ({response.status_code}): {response.text}')
    return response.json()


def independent_case(settings):
    with temporary_demo_client(settings) as (client,headers):
        result=call_json(client,headers,'POST','/api/v1/cases/CASE-001/assess')
        history=call_json(client,headers,'GET','/api/v1/cases/CASE-001/assessments')
        assert history[0]['id']==result['id']
        return {'caseWorkflow':result,'storedAssessmentCount':len(history),'policyIngestionInvoked':False}


def integrated(settings,*,approve_demo_rule=False):
    with temporary_demo_client(settings) as (client,headers):
        def call(method,path,**kwargs): return call_json(client,headers,method,path,**kwargs)
        before=call('POST','/api/v1/cases/CASE-001/assess')
        policy=call('POST','/api/v1/policies/upload',files={'file':('fictional.txt',SAMPLE.read_bytes(),'text/plain')},data={'title':'FICTIONAL Stage 3 demonstration','fictional':'true'})
        staged=call('POST','/api/v1/cases/CASE-001/assess')
        assert staged['riskFlags']==before['riskFlags']
        reviewed=None
        if approve_demo_rule:
            candidate=next((c for c in policy['candidates'] if known_sample_rule(c)),None)
            if candidate is None:
                raise RuntimeError('No exact known sample candidate is approvable. Review the returned candidates manually; do not weaken source checks.')
            reviewed=call('POST',f"/api/v1/rules/{candidate['ruleId']}/approve",json={'version':1,'reviewer':'Explicit scripted fictional-sample reviewer','reviewNote':'--approve-demo-rule explicitly requested. Exact source, effective date, flag and ten-day condition were verified against the fixed fictional sample. No real policy approved.'})
        after=call('POST','/api/v1/cases/CASE-001/assess')
        if reviewed: assert 'enhanced_demo_follow_up' in after['riskFlags']
        classification=call('POST','/api/v1/documents/CASE-005-DOC-1/classify',json={'fictional':True,'task':'evidence_sufficiency','text':'FICTIONAL recipe for soup: 2 cups water, tomatoes.'})
        evidence=call('POST','/api/v1/cases/CASE-005/assess')
        history=call('GET','/api/v1/cases/CASE-001/assessments')
        assert any(a['id']==before['id'] and a['riskFlags']==before['riskFlags'] for a in history)
        return {'health':call('GET','/health'),'storage':'Temporary local schema; removed after demo. No Supabase, bps_database or RiskSignal access.',
            'caseBeforeApproval':before,'policy':policy,'flagsWhileDraft':staged['riskFlags'],'reviewedSampleRule':reviewed,
            'caseAfterApproval':after,'unrelatedDocumentClassification':classification,'evidenceCaseWorkflow':evidence,'assessmentHistoryCount':len(history)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component',choices=['jev','policy','case','all'],default='all')
    parser.add_argument('--live',action='store_true',help='Explicitly call real providers using private .env keys; may incur API charges.')
    parser.add_argument('--approve-demo-rule',action='store_true',help='Explicitly simulate review of the exact known fictional sample in a temporary schema.')
    parser.add_argument('--output',help='Optional fictional response artifact, never credentials.')
    args=parser.parse_args()
    mode='live' if args.live else 'deterministic_mock'
    settings=Settings(jev_mode=mode,openai_mode=mode)
    required=[]
    if args.live:
        if args.component in {'jev','case','all'} and not settings.typesafe_api_key.get_secret_value(): required.append('TYPESAFE_API_KEY')
        if args.component in {'policy','case','all'} and not settings.openai_api_key.get_secret_value(): required.append('OPENAI_API_KEY')
    if required: parser.error('Configure the following keys in private .env (never chat): '+', '.join(required))
    result={'mode':mode,'providerCalls':'Real provider calls explicitly enabled' if args.live else 'No provider calls; explicitly labeled deterministic fixtures.'}
    if args.component in {'jev','all'}: result['independentJev']=independent_jev(settings)
    if args.component in {'policy','all'}: result['independentPolicy']=independent_policy(settings)
    if args.component in {'case','all'}: result['independentCaseGraph']=independent_case(settings)
    if args.component=='all': result['integratedWorkflows']=integrated(settings,approve_demo_rule=args.approve_demo_rule)
    output=json.dumps(result,indent=2)
    if args.output: Path(args.output).write_text(output+'\n')
    print(output)


if __name__=='__main__': main()
