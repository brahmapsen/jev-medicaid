from io import BytesIO
from datetime import date
import json
import pytest
import pymupdf
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy import select,func,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.config import Settings
from app.main import create_app
from app.db.models import CaseEvent,Case,Assessment

ADMIN={'X-Admin-Key':'stage2-test-admin'}


def pdf(text='FICTIONAL pay stub: gross wages 1800 dollars.'):
    document=pymupdf.open();page=document.new_page();page.insert_text((50,50),text);content=document.tobytes();document.close();return content


def upload(client,cid='CASE-001',rid='CASE-001-DOC-1',content=None,filename='fictional.pdf',mime='application/pdf'):
    return client.post(f'/api/v1/cases/{cid}/documents',headers=ADMIN,files={'file':(filename,content if content is not None else pdf(),mime)},data={'fictional':'true','requirementId':rid})


def test_full_document_followup_resolution_and_priority(api):
    client,engine=api
    assert client.get('/ready').json()['caseCount']==32
    assert client.get('/api/v1/cases/CASE-001').json()['priority']=='High'
    requested=client.post('/api/v1/cases/CASE-001/document-requests',headers=ADMIN,json={'requirementId':'CASE-001-DOC-1','message':'Please send a fictional pay stub.'})
    assert requested.status_code==201
    assert sum(r['status']=='Pending' for r in requested.json()['documentRequests'])==1
    content=pdf()
    first=upload(client,content=content)
    assert first.status_code==201,first.text
    assert first.json()['documentationRequirements'][0]['status']=='Submitted'
    download=client.get('/api/v1/documents/CASE-001-DOC-1/content',headers=ADMIN)
    assert download.status_code==200 and download.content==content
    assert download.headers['x-content-type-options']=='nosniff'
    assert upload(client).status_code==409
    assert upload(client,rid='CASE-001-DOC-2').status_code==201
    assert client.get('/api/v1/cases/CASE-001').json()['renewalStatus']=='Documents received'
    for rid in ['CASE-001-DOC-1','CASE-001-DOC-2']:
        reviewed=client.patch(f'/api/v1/cases/CASE-001/documents/{rid}/review',headers=ADMIN,json={'status':'Accepted','note':'Reviewed this fictional evidence.'})
        assert reviewed.status_code==200,reviewed.text
    assert reviewed.json()['renewalStatus']=='In review'
    done=client.patch('/api/v1/follow-ups/CASE-001-FOLLOW-1',headers=ADMIN,json={'status':'Completed','note':'Beneficiary supplied fictional examples.'})
    assert done.status_code==200
    assert client.patch('/api/v1/follow-ups/CASE-001-FOLLOW-1',headers=ADMIN,json={'status':'Completed','note':'Again'}).status_code==409
    assessment=client.post('/api/v1/cases/CASE-001/assess').json()
    assert assessment['priority']=='Medium' and 'missing_documents' not in assessment['riskFlags']
    assert client.get('/api/v1/dashboard/summary').json()['missing']==25
    audit=client.get('/api/v1/audit?caseId=CASE-001',headers=ADMIN).json()
    actions={e['action'] for e in audit}
    assert {'document_requested','document_uploaded','document_downloaded','document_reviewed','follow_up_completed','case_assessed'}<=actions
    event=next(e for e in audit if e['action']=='document_uploaded' and e['payload']['requirementId']=='CASE-001-DOC-1')
    assert event['payload']['requestId']==first.headers['x-request-id']
    assert 'contentBase64' not in json.dumps(audit)
    assert event['actor']=='Beneficiary'


def test_correction_resubmission_and_status_guards(api):
    client,_=api
    assert client.patch('/api/v1/cases/CASE-001/status',headers=ADMIN,json={'status':'Submitted to agency','note':'Cannot skip documents'}).status_code==409
    assert client.patch('/api/v1/cases/CASE-001/documents/CASE-001-DOC-1/review',headers=ADMIN,json={'status':'Accepted','note':'Not uploaded'}).status_code==409
    assert upload(client).status_code==201
    correction=client.patch('/api/v1/cases/CASE-001/documents/CASE-001-DOC-1/review',headers=ADMIN,json={'status':'Needs Correction','note':'Please supply a fictional current pay stub.'})
    assert correction.status_code==200 and correction.json()['renewalStatus']=='Awaiting beneficiary'
    assert correction.json()['documentationRequirements'][0]['status']=='Needs Correction'
    assert upload(client).status_code==201
    # Seeded accepted case can submit, but cannot jump straight to Outcome recorded.
    assert client.patch('/api/v1/cases/CASE-004/status',headers=ADMIN,json={'status':'Outcome recorded','note':'Skip agency submission'}).status_code==409
    assert client.patch('/api/v1/cases/CASE-004/status',headers=ADMIN,json={'status':'Submitted to agency','note':'Fictional agency handoff recorded'}).status_code==200
    outcome=client.patch('/api/v1/cases/CASE-004/status',headers=ADMIN,json={'status':'Outcome recorded','note':'Recorded fictional workflow outcome; no eligibility decision.'})
    assert outcome.status_code==200 and outcome.json()['workflowStage']==6
    assert client.patch('/api/v1/cases/CASE-004/facts',headers=ADMIN,json={'fictional':True,'incomeCurrent':2000,'note':'Closed'}).status_code==409
    assert client.get('/api/v1/dashboard/summary').json()['active']==31


def test_portal_messages_notes_tasks_facts_and_state(api):
    client,engine=api
    assert client.get('/api/v1/beneficiary/CASE-001/renewal').status_code==200
    sent=client.post('/api/v1/beneficiary/CASE-008/messages',headers=ADMIN,json={'fictional':True,'actor':'Beneficiary','text':'My fictional reply.'})
    assert sent.status_code==201
    assert client.get('/api/v1/beneficiary/CASE-008/messages').json()[-1]['text']=='My fictional reply.'
    assert 'outreach_unanswered' not in client.post('/api/v1/cases/CASE-008/assess').json()['riskFlags']
    note=client.post('/api/v1/cases/CASE-001/notes',headers=ADMIN,json={'note':'  Fictional note  '})
    assert note.status_code==201 and note.json()['description']=='Fictional note'
    assert client.post('/api/v1/cases/CASE-001/reviews',headers=ADMIN).status_code==201
    task=client.post('/api/v1/follow-ups',headers=ADMIN,json={'caseId':'CASE-001','title':'Fictional call','dueDate':'2026-11-07'})
    assert task.status_code==201
    assert any(t['id']==task.json()['id'] for t in client.get('/api/v1/follow-ups?caseId=CASE-001').json())
    facts=client.patch('/api/v1/cases/CASE-002/facts',headers=ADMIN,json={'fictional':True,'incomeCurrent':2400,'renewalDueDate':'2026-11-29','note':'Fictional scenario facts'})
    assert facts.status_code==200 and facts.json()['renewalDueDate']=='2026-11-29'
    assert 'income_changed' in facts.json()['riskFlags']
    assert client.get('/api/v1/beneficiaries/DEMO-1001/case').json()['caseId']=='CASE-001'
    assert client.get('/api/v1/beneficiaries/UNKNOWN/case').status_code==404
    assert client.get('/api/v1/beneficiary/UNKNOWN/messages').status_code==404
    state=client.get('/api/v1/demo/state').json()
    assert state['version']==1 and len(state['cases'])==32 and 'selectedBeneficiaryId' not in state
    assert 'latestAssessmentId' not in next(c for c in state['cases'] if c['caseId']=='CASE-004')
    assert 'metadata' not in state['cases'][0]['documentationRequirements'][0]
    activity=client.get('/api/v1/activity?caseId=CASE-001&actor=Care%20worker').json()
    assert any(e['id']==note.json()['id'] for e in activity)
    assert client.get('/api/v1/audit?action=case_facts_updated',headers=ADMIN).json()[0]['action']=='case_facts_updated'


@pytest.mark.parametrize('content,filename,mime',[(b'invalid','fake.pdf','application/pdf'),(b'invalid','fake.png','image/png'),(b'hello','fake.exe','application/pdf'),(b'hello','../fake.pdf','application/pdf'),(b'hello','fake.pdf','text/plain'),(b'','fake.pdf','application/pdf')])
def test_invalid_uploads_do_not_mutate_case(api,content,filename,mime):
    client,engine=api
    response=upload(client,content=content,filename=filename,mime=mime)
    assert response.status_code in {413,415,422}
    assert client.get('/api/v1/cases/CASE-001').json()['documentationRequirements'][0]['status']=='Requested'
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(CaseEvent).where(CaseEvent.kind=='document_upload'))==0


@pytest.mark.parametrize('format,mime,filename',[('PNG','image/png','fictional.png'),('JPEG','image/jpeg','fictional.jpg')])
def test_image_validation_and_no_invented_ocr(api,format,mime,filename):
    client,engine=api
    image=Image.new('RGB',(4,4),'white');buffer=BytesIO();image.save(buffer,format=format)
    response=upload(client,content=buffer.getvalue(),filename=filename,mime=mime)
    assert response.status_code==201,response.text
    with Session(engine) as db:
        evidence=db.get(Case,'CASE-001').data['documentEvidence']['CASE-001-DOC-1']
        assert evidence['text']=='' and evidence['source']=='image_without_ocr'
    classification=client.post('/api/v1/documents/CASE-001-DOC-1/classify',headers=ADMIN,json={'fictional':True}).json()
    assert classification['status']=='not_evaluated'


def test_request_and_file_size_limits(api):
    client,_=api
    response=upload(client,content=b'%PDF-'+b'x'*(5*1024*1024))
    assert response.status_code==413
    response=client.post('/api/v1/cases/CASE-001/notes',headers={**ADMIN,'Content-Length':str(7*1024*1024)},content=b'{}')
    assert response.status_code==413 and response.headers['x-request-id']
    def chunks():
        yield b'--testboundary\r\nContent-Disposition: form-data; name="file"; filename="fictional.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        yield b'x'*(3*1024*1024)
        yield b'x'*(3*1024*1024)
        yield b'\r\n--testboundary--\r\n'
    response=client.post('/api/v1/cases/CASE-001/documents',headers={**ADMIN,'Content-Type':'multipart/form-data; boundary=testboundary'},content=chunks())
    assert response.status_code==413


def test_audit_append_only_and_reset_retention(api):
    client,engine=api
    client.post('/api/v1/cases/CASE-001/notes',headers=ADMIN,json={'note':'Audit-preserved note'})
    records=client.get('/api/v1/audit',headers=ADMIN).json()
    note_id=next(r['id'] for r in records if r['action']=='case_note_added')
    with Session(engine) as db:
        event=db.get(CaseEvent,note_id);event.payload={'action':'tampered'}
        with pytest.raises(IntegrityError): db.flush()
        db.rollback()
        db.delete(db.get(CaseEvent,note_id))
        with pytest.raises(IntegrityError): db.flush()
        db.rollback()
    response=client.post('/api/v1/demo/reset',headers=ADMIN,json={})
    assert response.status_code==200
    assert any(r['id']==note_id for r in client.get('/api/v1/audit',headers=ADMIN).json())


def test_protected_mutations_and_invalid_inputs(api):
    client,_=api
    for method,path,body in [
        ('POST','/api/v1/cases/CASE-001/notes',{'note':'x'}),
        ('PATCH','/api/v1/cases/CASE-001/status',{'status':'In progress','note':'x'}),
        ('POST','/api/v1/follow-ups',{'caseId':'CASE-001','title':'x','dueDate':'2026-11-04'}),
        ('POST','/api/v1/beneficiary/CASE-001/messages',{'fictional':True,'text':'x'}),
    ]:
        assert client.request(method,path,json=body).status_code==401
    assert client.get('/api/v1/audit').status_code==401
    assert client.get('/api/v1/documents/CASE-005-DOC-1/content',headers=ADMIN).status_code==404
    assert client.post('/api/v1/cases/CASE-001/notes',headers=ADMIN,json={'note':'   '}).status_code==422
    assert client.post('/api/v1/beneficiary/CASE-001/messages',headers=ADMIN,json={'fictional':False,'text':'x'}).status_code==422
    assert client.patch('/api/v1/cases/CASE-001/facts',headers=ADMIN,json={'fictional':True,'note':'No fields'}).status_code==422
    assert client.patch('/api/v1/cases/CASE-001/facts',headers=ADMIN,json={'fictional':True,'note':'Null deadline','renewalDueDate':None}).status_code==422
    assert client.patch('/api/v1/follow-ups/UNKNOWN',headers=ADMIN,json={'status':'Completed','note':'x'}).status_code==404
    assert client.post('/api/v1/cases/CASE-001/document-requests',headers=ADMIN,json={'requirementId':'UNKNOWN','message':'x'}).status_code==404


def test_render_guard_and_reset_disabled(database):
    settings,_=database
    with pytest.raises(RuntimeError,match='Render demo requires'):
        create_app(settings.model_copy(update={'app_environment':'render'}))
    with TestClient(create_app(settings.model_copy(update={'enable_demo_reset':False}))) as client:
        assert client.post('/api/v1/demo/reset',headers=ADMIN,json={}).status_code==403


def test_failed_mutation_has_no_partial_activity_or_audit(api):
    client,engine=api
    before=client.get('/api/v1/audit',headers=ADMIN).json()
    assert client.patch('/api/v1/cases/CASE-001/status',headers=ADMIN,json={'status':'Outcome recorded','note':'Invalid transition'}).status_code==409
    assert client.get('/api/v1/audit',headers=ADMIN).json()==before


def test_worklist_batches_remote_database_queries(api):
    from sqlalchemy import event
    client,_=api;queries=[]
    engine=client.app.state.engine
    def count_queries(conn,cursor,statement,parameters,context,executemany): queries.append(statement)
    event.listen(engine,'before_cursor_execute',count_queries)
    try:
        result=client.get('/api/v1/worklist')
    finally:
        event.remove(engine,'before_cursor_execute',count_queries)
    assert result.status_code==200 and len(result.json())==32
    assert len(queries)<=6, len(queries)


def test_six_demo_scenarios_use_real_endpoints(database):
    from scripts.demonstrate_stage4 import demonstrate
    result=demonstrate(approve_demo_rule=True)
    assert result['5_resolved_recalculated']['afterPriority']=='Medium'
    assert result['6_policy_ingestion_and_review']['approved']
    assert result['health']['stage']==4


def test_evaluation_metrics_do_not_hide_provider_failures():
    from scripts.evaluate_jev import evaluate
    from app.services.jev_classifier import JevClassifier
    settings=Settings(_env_file=None,jev_mode='deterministic_mock')
    result=evaluate(settings)
    assert result['mode']=='deterministic_mock' and result['metrics']['total']==18
    assert result['metrics']['correct']==18 and result['metrics']['uncertainLabels']==1
    failed=evaluate(Settings(_env_file=None))
    assert failed['metrics']['notEvaluated']==18
    assert failed['metrics']['accuracyAllExamples']==0 and failed['metrics']['accuracyEvaluated'] is None


def test_render_assessment_requires_admin_with_models_disabled(database):
    from pydantic import SecretStr
    settings,_=database
    settings=settings.model_copy(update={'app_environment':'render','enable_demo_reset':False,'admin_api_key':SecretStr('render-demo-key-0123456789-abcdefghijklmnopqrstuvwxyz')})
    with TestClient(create_app(settings)) as client:
        assert client.post('/api/v1/cases/CASE-001/assess').status_code==401
        assert client.post('/api/v1/cases/CASE-001/assess',headers={'X-Admin-Key':settings.admin_api_key.get_secret_value()}).status_code==201


def test_active_filters_match_dashboard_after_closing_a_case(api):
    client,_=api
    client.patch('/api/v1/cases/CASE-004/status',headers=ADMIN,json={'status':'Submitted to agency','note':'Fictional handoff'})
    client.patch('/api/v1/cases/CASE-004/status',headers=ADMIN,json={'status':'Outcome recorded','note':'Fictional workflow outcome'})
    summary=client.get('/api/v1/dashboard/summary').json()
    assert summary['active']==len(client.get('/api/v1/worklist?activeOnly=true').json())
    assert summary['outstandingFollowUpTasks']==len(client.get('/api/v1/follow-ups?status=Pending&activeOnly=true').json())


def test_request_logs_correlate_without_contents_or_secrets(api,monkeypatch):
    from app.core.middleware import logger
    client,_=api;logs=[]
    monkeypatch.setattr(logger,'info',logs.append)
    response=client.post('/api/v1/cases/CASE-001/notes?private_query=never-log-this',headers=ADMIN,json={'note':'private-content-marker'})
    assert response.status_code==201
    record=json.loads(logs[-1])
    assert record['requestId']==response.headers['x-request-id']
    assert record['route']=='/api/v1/cases/{case_id}/notes'
    serialized=json.dumps(logs)
    assert 'private-content-marker' not in serialized and 'never-log-this' not in serialized and ADMIN['X-Admin-Key'] not in serialized
