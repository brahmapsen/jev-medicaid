from datetime import date
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query, Request, Header
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Assessment
from app.db.session import get_session
from app.schemas.cases import ActivityEvent, DocumentRequirement, Priority, RenewalCase, RenewalStatus, TaskStatus
from app.schemas.rules import AssessmentResult
from app.services.case_assessment import OUTSTANDING, assess_case, find_case, project_case
from app.services.dashboard import all_cases

router=APIRouter(prefix='/api/v1',tags=['Cases'])
DB=Annotated[Session,Depends(get_session,scope="function")]


@router.get('/cases',response_model=list[RenewalCase],response_model_exclude_none=True)
@router.get('/worklist',response_model=list[RenewalCase],response_model_exclude_none=True,tags=['Dashboard'])
def list_cases(db: DB,search: str=Query('',max_length=200),priority: Priority | Literal['']='',status: RenewalStatus | Literal['']='',
    missing_only: bool=Query(False,alias='missingOnly'),assigned_caseworker: str | None=Query(None,alias='assignedCaseworker'),
    follow_up_status: TaskStatus | None=Query(None,alias='followUpStatus'),sort: Literal['due-asc','due-desc','priority']='priority',
    due_from: date | None=Query(None,alias='dueFrom'),due_to: date | None=Query(None,alias='dueTo'),active_only: bool=Query(False,alias='activeOnly')):
    from fastapi import HTTPException
    if due_from and due_to and due_from>due_to:
        raise HTTPException(422,detail={'code':'invalid_date_range','message':'dueFrom must not exceed dueTo.'})
    query=search.strip().casefold()
    cases=[c for c in all_cases(db) if (not query or query in f'{c.beneficiary_name} {c.beneficiary_id}'.casefold())
        and (not active_only or c.renewal_status!='Outcome recorded') and (not priority or c.priority==priority) and (not status or c.renewal_status==status)
        and (not missing_only or any(d.status in OUTSTANDING for d in c.documentation_requirements))
        and (not assigned_caseworker or c.assigned_caseworker==assigned_caseworker)
        and (not follow_up_status or any(t.status==follow_up_status for t in c.follow_ups))
        and (not due_from or c.renewal_due_date>=due_from) and (not due_to or c.renewal_due_date<=due_to)]
    if sort=='due-asc': return sorted(cases,key=lambda c:(c.renewal_due_date,c.case_id))
    if sort=='due-desc': return sorted(cases,key=lambda c:(-c.renewal_due_date.toordinal(),c.case_id))
    return sorted(cases,key=lambda c:({'High':0,'Medium':1,'Low':2}[c.priority],c.renewal_due_date,c.case_id))


@router.get('/cases/{case_id}',response_model=RenewalCase,response_model_exclude_none=True)
def get_case(case_id: str,db: DB):
    return project_case(db,find_case(db,case_id))


@router.get('/cases/{case_id}/documents',response_model=list[DocumentRequirement],response_model_exclude_none=True)
def get_documents(case_id: str,db: DB):
    return project_case(db,find_case(db,case_id)).documentation_requirements


@router.get('/cases/{case_id}/activity',response_model=list[ActivityEvent])
def get_activity(case_id: str,db: DB):
    return sorted(project_case(db,find_case(db,case_id)).activity_history,key=lambda e:(e.timestamp,e.id),reverse=True)


@router.post('/cases/{case_id}/assess',response_model=AssessmentResult,status_code=201)
def assess(case_id: str,request: Request,db: DB,x_admin_key: str | None=Header(default=None)):
    settings=request.app.state.settings
    if settings.app_environment=='render' or settings.jev_mode=='live' or settings.openai_mode=='live':
        from app.core.security import require_admin
        require_admin(request,x_admin_key)
    return assess_case(db,case_id,settings,classifier=request.app.state.classifier,explainer=request.app.state.explainer)


@router.get('/cases/{case_id}/assessments',response_model=list[AssessmentResult])
def assessments(case_id: str,db: DB):
    find_case(db,case_id)
    return [AssessmentResult.model_validate(a.data) for a in db.scalars(select(Assessment).where(Assessment.case_id==case_id).order_by(Assessment.evaluated_at.desc(),Assessment.id.desc()))]


from app.core.security import require_admin
from app.schemas.mutations import NoteInput,StatusInput,FactsPatch,DocumentRequestInput,DocumentReviewInput
from app.services import case_mutations as mutations


@router.post('/cases/{case_id}/notes',response_model=ActivityEvent,status_code=201,dependencies=[Depends(require_admin)])
def add_note(case_id: str,body: NoteInput,db: DB):
    return mutations.note_case(db,case_id,body.note)


@router.post('/cases/{case_id}/reviews',response_model=ActivityEvent,status_code=201,dependencies=[Depends(require_admin)])
def mark_reviewed(case_id: str,db: DB):
    return mutations.mark_reviewed(db,case_id)


@router.patch('/cases/{case_id}/status',response_model=RenewalCase,response_model_exclude_none=True,dependencies=[Depends(require_admin)])
def update_status(case_id: str,body: StatusInput,db: DB):
    return mutations.update_status(db,case_id,body)


@router.patch('/cases/{case_id}/facts',response_model=RenewalCase,response_model_exclude_none=True,dependencies=[Depends(require_admin)])
def patch_facts(case_id: str,body: FactsPatch,db: DB):
    return mutations.patch_facts(db,case_id,body)


@router.post('/cases/{case_id}/document-requests',response_model=RenewalCase,response_model_exclude_none=True,status_code=201,dependencies=[Depends(require_admin)])
def request_document(case_id: str,body: DocumentRequestInput,db: DB):
    return mutations.request_document(db,case_id,body)


@router.patch('/cases/{case_id}/documents/{requirement_id}/review',response_model=RenewalCase,response_model_exclude_none=True,dependencies=[Depends(require_admin)])
def review_document(case_id: str,requirement_id: str,body: DocumentReviewInput,db: DB):
    return mutations.review_document(db,case_id,requirement_id,body)


@router.get('/beneficiaries/{beneficiary_id}/case',response_model=RenewalCase,response_model_exclude_none=True)
def beneficiary_case(beneficiary_id: str,db: DB):
    from app.db.models import Case
    from fastapi import HTTPException
    row=db.scalar(select(Case).where(Case.beneficiary_id==beneficiary_id))
    if row is None: raise HTTPException(404,detail={'code':'beneficiary_not_found','message':'Fictional beneficiary not found.'})
    return project_case(db,row)


@router.get('/activity',response_model=list[ActivityEvent])
def all_activity(db: DB,case_id: str | None=Query(None,alias='caseId'),actor: str | None=None):
    from app.db.models import CaseEvent
    if case_id: find_case(db,case_id)
    stmt=select(CaseEvent).where(CaseEvent.kind=='activity').order_by(CaseEvent.timestamp.desc(),CaseEvent.id.desc())
    if case_id: stmt=stmt.where(CaseEvent.case_id==case_id)
    if actor: stmt=stmt.where(CaseEvent.actor==actor)
    return [ActivityEvent.model_validate(row.payload) for row in db.scalars(stmt)]
