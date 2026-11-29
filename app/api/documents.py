from copy import deepcopy
from fastapi import APIRouter,Depends,HTTPException,Request
from sqlalchemy import select
from app.api.cases import DB
from app.core.security import require_admin
from app.db.models import CaseEvent,Case
from app.db.seed import audit
from app.schemas.classification import ClassificationInput,ClassificationResult,DocumentClassificationInput
from app.services.case_assessment import calculate,find_case
from app.services.jev_classifier import JevClassifier

router=APIRouter(prefix='/api/v1',tags=['Classifications'])


def classifier(request):
    return request.app.state.classifier


def save_classification(db,result,case_id=None):
    from uuid import uuid4
    db.add(CaseEvent(id=str(uuid4()),case_id=case_id,kind='classification',actor='System',timestamp=result.evaluated_at,payload=result.model_dump(mode='json',by_alias=True)))
    audit(db,'document_classified' if result.document_id else 'bounded_classification',{'task':result.task,'documentId':result.document_id,'status':result.status,'modelId':result.model_id},case_id)
    db.flush()
    return result


@router.post('/classifications',response_model=ClassificationResult,dependencies=[Depends(require_admin)])
def classify_input(body: ClassificationInput,request: Request,db: DB):
    facts=None;flags=None
    if body.case_id and body.task!='follow_up': find_case(db,body.case_id)
    if body.task=='follow_up':
        if not body.case_id: raise HTTPException(422,detail={'code':'case_required','message':'follow_up requires caseId; facts are loaded from the database.'})
        _,assessment=calculate(db,find_case(db,body.case_id))
        facts={k:v for k,v in assessment.input_facts.items() if k!='priorityPolicy'};flags=assessment.risk_flags
    result=classifier(request).classify(body.task,text=body.text,requested_evidence=body.requested_evidence,facts=facts,risk_flags=flags)
    return save_classification(db,result,body.case_id)


@router.post('/documents/{document_id}/classify',response_model=ClassificationResult,dependencies=[Depends(require_admin)])
def classify_document(document_id: str,body: DocumentClassificationInput,request: Request,db: DB):
    case_id=document_id.split('-DOC-')[0]
    row=find_case(db,case_id,lock=True)
    requirement=next((r for r in row.data['documentationRequirements'] if r['id']==document_id and r.get('metadata')),None)
    if requirement is None:
        raise HTTPException(404,detail={'code':'document_not_found','message':'Submitted fictional document metadata was not found.'})
    evidence=row.data.get('documentEvidence',{}).get(document_id,{})
    text=body.text if body.text is not None else evidence.get('text','')
    if body.text is not None:
        data=deepcopy(row.data)
        data.setdefault('documentEvidence',{})[document_id]={'text':body.text,'source':'explicit_fictional_description','confirmedFictional':True}
        row.data=data
    result=classifier(request).classify(body.task,text=text,requested_evidence=requirement['name'])
    result.document_id=document_id
    return save_classification(db,result,row.id)


from typing import Annotated
from fastapi import File,Form,UploadFile
from fastapi.responses import Response
from app.schemas.cases import RenewalCase
from app.services.document_uploads import submit_document,stored_document


@router.post('/cases/{case_id}/documents',response_model=RenewalCase,response_model_exclude_none=True,status_code=201,dependencies=[Depends(require_admin)],tags=['Documents'])
async def upload_document(case_id: str,request: Request,db: DB,file: Annotated[UploadFile,File()],requirement_id: Annotated[str,Form(alias='requirementId',min_length=1,max_length=100)],fictional: Annotated[bool,Form()]):
    if not fictional: raise HTTPException(422,detail={'code':'fictional_required','message':'Only explicitly fictional example files are accepted.'})
    try:
        content=await file.read(request.app.state.settings.max_upload_bytes+1)
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(submit_document,db,case_id,requirement_id,content,file.filename or '',file.content_type or '',request.app.state.settings)
    finally: await file.close()


@router.get('/documents/{document_id}/content',response_class=Response,dependencies=[Depends(require_admin)],tags=['Documents'])
def download_document(document_id: str,db: DB):
    import base64
    from urllib.parse import quote
    from app.db.seed import audit
    record=stored_document(db,document_id)
    audit(db,'document_downloaded',{'documentId':document_id,'uploadId':record.id},record.case_id,actor='Care worker')
    payload=record.payload
    return Response(content=base64.b64decode(payload['contentBase64']),media_type=payload['contentType'],headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(payload['filename'],safe='')})
