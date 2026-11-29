from copy import deepcopy
from datetime import date, timedelta
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.models import Assessment, Case, CaseEvent, FollowUpTask, RuleVersion
from app.db.seed import SEED_VERSION, seed_database,seed_records
from app.services.case_assessment import calculate,find_case,project_case
from scripts.migrate_database import migrate


def test_frontend_seed_identity_and_shapes(api):
    client,engine=api
    result=client.get('/api/v1/cases?sort=due-asc')
    assert result.status_code==200
    cases=result.json()
    assert len(cases)==32 and len({c['caseId'] for c in cases})==32
    first=client.get('/api/v1/cases/CASE-001').json()
    assert first['beneficiaryName']=='Alex Morgan (fictional)'
    assert first['beneficiaryId']=='DEMO-1001' and first['renewalDueDate']=='2026-11-09'
    assert first['renewalStatus']=='Awaiting beneficiary' and first['priority']=='High'
    assert first['documentationRequirements'][0]['status']=='Requested'
    assert first['followUps'][0]['id']=='CASE-001-FOLLOW-1'
    assert first['messages'][0]['actor']=='Care worker'
    assert first['referenceDate']=='2026-11-04'
    assert client.get('/api/v1/cases/CASE-005').json()['priority']=='Low' # submitted is not missing
    assert client.get('/api/v1/cases/UNKNOWN').status_code==404
    assert client.get('/api/v1/demo/status').json()['caseCount']==32
    assert client.get('/api/v1/cases/CASE-001/documents').status_code==200
    activity=client.get('/api/v1/cases/CASE-001/activity').json()
    assert len(activity)==2 and activity[0]['id']=='CASE-001-EVENT-2'


def test_assessment_persistence_and_provenance(api):
    client,engine=api
    response=client.post('/api/v1/cases/CASE-001/assess')
    assert response.status_code==201
    assessment=response.json()
    flags=set(assessment['riskFlags'])
    assert {'deadline_7_days','deadline_30_days','missing_documents'}<=flags
    assert assessment['classifications'][0]['status']=='not_evaluated'
    assert assessment['explanationSource']=='deterministic'
    assert assessment['workflowTrace'][-1]=='save_assessment'
    assert any(r['status']=='insufficient_data' for r in assessment['ruleResults'])
    history=client.get('/api/v1/cases/CASE-001/assessments').json()
    assert history==[assessment]
    assert client.get('/api/v1/cases/CASE-001').json()['latestAssessmentId']==assessment['id']
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Assessment))==1
        assert any(e.payload.get('action')=='case_assessed' for e in db.scalars(select(CaseEvent).where(CaseEvent.kind=='audit')))
    preview=client.post('/api/v1/rules/evaluate',json={'caseId':'CASE-001','referenceDate':'2026-11-10'}).json()
    assert preview['id'] is None and 'deadline_passed' in preview['riskFlags']
    assert len(client.get('/api/v1/cases/CASE-001/assessments').json())==1


def test_dashboard_filter_and_worklist_agree(api):
    client,_=api
    cases=client.get('/api/v1/cases').json(); summary=client.get('/api/v1/dashboard/summary').json()
    assert summary['totalRenewalCases']==32 and summary['active']==32
    assert summary['high']==len(client.get('/api/v1/worklist?priority=High').json())
    assert summary['missing']==len(client.get('/api/v1/worklist?missingOnly=true').json())
    assert summary['dueSoon']==summary['dueWithin30Days']
    assert summary['dueWithin7Days']==sum(0<=(date.fromisoformat(c['renewalDueDate'])-date(2026,11,4)).days<=7 for c in cases)
    assert summary['outstandingFollowUpTasks']==len(client.get('/api/v1/follow-ups?status=Pending').json())
    assert sum(d['value'] for d in summary['distribution'])==summary['active']
    assert len(client.get('/api/v1/worklist?search=DEMO-1001').json())==1
    assert len(client.get('/api/v1/worklist?assignedCaseworker=Sam%20Carter%20%28demo%29').json())==11
    assert client.get('/api/v1/worklist?priority=Critical').status_code==422
    assert client.get('/api/v1/worklist?dueFrom=2026-12-01&dueTo=2026-11-01').status_code==422
    assert client.post('/api/v1/rules/evaluate',json={'caseId':'CASE-001','referenceDate':'bad'}).status_code==422
    assert len(client.get('/api/v1/follow-ups?caseId=CASE-001&dueOnOrBefore=2026-11-04').json())==1


def test_admin_reset_is_scoped_and_preserves_rules_and_audits(api):
    client,engine=api
    assert client.post('/api/v1/demo/reset',json={}).status_code==401
    assert client.post('/api/v1/demo/reset',json={},headers={'X-Admin-Key':'wrong'}).status_code==401
    client.post('/api/v1/cases/CASE-001/assess')
    before=client.get('/api/v1/cases').json()
    response=client.post('/api/v1/demo/reset',json={'referenceDate':'2026-11-04'},headers={'X-Admin-Key':'stage2-test-admin'})
    assert response.status_code==200
    after=client.get('/api/v1/cases').json()
    for c in before: c.pop('latestAssessmentId',None)
    for c in after: c.pop('latestAssessmentId',None)
    assert before==after
    assert client.get('/api/v1/cases/CASE-001/assessments').json()==[]
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(RuleVersion))==8
        assert db.scalar(select(func.count()).select_from(CaseEvent).where(CaseEvent.kind=='audit'))==3
    assert client.post('/api/v1/demo/reset',json={'referenceDate':'2027-01-01'},headers={'X-Admin-Key':'stage2-test-admin'}).status_code==200
    assert client.get('/api/v1/cases/CASE-001').json()['renewalDueDate']=='2027-01-06'


def test_missing_docs_resolved_recalculates_without_ai(api):
    client,engine=api
    assert client.get('/api/v1/cases/CASE-001').json()['priority']=='High'
    # Stage 4 supplies upload/review mutations. Exercise the real persistence service in Stage 2.
    with Session(engine) as db,db.begin():
        row=find_case(db,'CASE-001',lock=True); data=deepcopy(row.data)
        for d in data['documentationRequirements']: d['status']='Accepted'
        row.data=data
        for task in db.scalars(select(FollowUpTask).where(FollowUpTask.case_id==row.id)): task.status='Completed'
    result=client.post('/api/v1/cases/CASE-001/assess').json()
    assert result['priority']=='Medium' and 'missing_documents' not in result['riskFlags']
    assert client.get('/api/v1/cases/CASE-001').json()['priority']=='Medium'


def test_income_change_no_response_and_overdue(api):
    client,_=api
    for cid,flag in [('CASE-003','income_changed'),('CASE-008','outreach_unanswered'),('CASE-009','deadline_passed')]:
        result=client.post(f'/api/v1/cases/{cid}/assess').json()
        assert flag in result['riskFlags']


def test_rule_approval_versions_and_historical_assessment(api):
    client,engine=api
    old=client.post('/api/v1/cases/CASE-001/assess').json()
    with Session(engine) as db,db.begin():
        row=db.get(RuleVersion,('DEMO-DUE-7',1))
        draft=RuleVersion(rule_id=row.rule_id,version=2,status='draft',effective_date=row.effective_date,data={**row.data,'version':2})
        db.add(draft)
    assert next(r for r in client.post('/api/v1/cases/CASE-001/assess').json()['ruleResults'] if r['ruleId']=='DEMO-DUE-7')['version']==1
    with Session(engine) as db,db.begin():
        db.get(RuleVersion,('DEMO-DUE-7',1)).status='superseded';db.flush()
        db.get(RuleVersion,('DEMO-DUE-7',2)).status='approved'
    new=client.post('/api/v1/cases/CASE-001/assess').json()
    assert next(r for r in new['ruleResults'] if r['ruleId']=='DEMO-DUE-7')['version']==2
    historical=next(a for a in client.get('/api/v1/cases/CASE-001/assessments').json() if a['id']==old['id'])
    assert next(r for r in historical['ruleResults'] if r['ruleId']=='DEMO-DUE-7')['version']==1
    with Session(engine) as db:
        db.get(RuleVersion,('DEMO-DUE-7',1)).status='approved'
        with pytest.raises(IntegrityError): db.flush()
        db.rollback()


def test_migrations_idempotent_and_no_public_table_changes(database):
    settings,engine=database
    migrate(settings)
    with engine.connect() as conn:
        tables=set(conn.scalars(text('SELECT tablename FROM pg_tables WHERE schemaname=:schema'),{'schema':settings.db_schema}))
        assert tables=={'cases','follow_up_tasks','case_events','policy_documents','rule_versions','assessments','_migrations'}
        assert conn.scalar(text("SELECT count(*) FROM pg_tables WHERE schemaname='public'"))==0


def test_unknown_seed_reset_rolls_back(api):
    client,engine=api
    with Session(engine) as db,db.begin(): db.get(Case,'CASE-001').seed_version='unknown'
    with Session(engine) as db:
        with pytest.raises(ValueError,match='Reset refused'): seed_database(db,date(2026,11,4),reset=True)
        db.rollback()
        assert db.scalar(select(func.count()).select_from(Case))==32


def test_25_day_complete_documents_scenario(api):
    client,engine=api
    with Session(engine) as db,db.begin():
        row=find_case(db,'CASE-004',lock=True)
        row.renewal_due_date=row.reference_date+timedelta(days=25)
    result=client.post('/api/v1/cases/CASE-004/assess').json()
    assert result['priority']=='Low'
    assert 'deadline_30_days' in result['riskFlags']
    assert 'missing_documents' not in result['riskFlags']


def test_terminal_and_awaiting_review_metrics(api):
    client,engine=api
    before=client.get('/api/v1/dashboard/summary').json()
    with Session(engine) as db,db.begin():
        row=find_case(db,'CASE-001',lock=True)
        row.renewal_status='Outcome recorded'
    after=client.get('/api/v1/dashboard/summary').json()
    assert after['active']==before['active']-1 and after['high']==before['high']-1
    assert after['missing']==before['missing']-1
    assert after['outstandingFollowUpTasks']==before['outstandingFollowUpTasks']-1
    result=client.post('/api/v1/cases/CASE-001/assess').json()
    assert result['priority']=='Low' and 'deadline_7_days' not in result['riskFlags']
    submitted=client.get('/api/v1/cases/CASE-005').json()
    assert 'missing_documents' not in submitted['riskFlags']


def test_reset_failure_is_useful_http_conflict(api):
    client,engine=api
    with Session(engine) as db,db.begin(): db.get(Case,'CASE-001').seed_version='unknown'
    response=client.post('/api/v1/demo/reset',json={},headers={'X-Admin-Key':'stage2-test-admin'})
    assert response.status_code==409 and response.json()['detail']['code']=='reset_refused'
    assert client.get('/api/v1/demo/status').status_code==409


def test_db_constraints_and_seed_transaction_rollback(database):
    _,engine=database
    with Session(engine) as db:
        with pytest.raises(IntegrityError):
            db.add(FollowUpTask(id='orphan',case_id='CASE-999',title='test',due_date=date(2026,11,4),status='Pending'));db.flush()
        db.rollback()
        with pytest.raises(ValueError,match='already exist'): seed_database(db,date(2026,11,4))
        db.rollback()
        assert db.scalar(select(func.count()).select_from(Case))==32


def test_all_32_cases_match_frontend_golden_fixture(api):
    import json
    from pathlib import Path
    client,_=api
    frontend=json.loads((Path(__file__).parent/'fixtures/frontend_seed_2026-11-04.json').read_text())
    actual={c['caseId']:c for c in client.get('/api/v1/cases').json()}
    for original in frontend['cases']:
        backend=actual[original['caseId']]
        for key,value in original.items():
            assert backend[key]==value, (original['caseId'],key)
