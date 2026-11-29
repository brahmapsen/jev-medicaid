from datetime import date
from fastapi import APIRouter, Query, Depends
from app.api.cases import DB
from app.schemas.cases import FollowUpWithCase, TaskStatus
from app.services.dashboard import all_cases

router=APIRouter(prefix='/api/v1',tags=['Follow-ups'])


@router.get('/follow-ups',response_model=list[FollowUpWithCase],response_model_exclude_none=True)
def list_followups(db: DB,case_id: str | None=Query(None,alias='caseId'),status: TaskStatus | None=None,due_on_or_before: date | None=Query(None,alias='dueOnOrBefore'),active_only: bool=Query(False,alias='activeOnly')):
    return sorted([FollowUpWithCase(**t.model_dump(),case_id=c.case_id,beneficiary_name=c.beneficiary_name) for c in all_cases(db) for t in c.follow_ups
        if (not active_only or c.renewal_status!='Outcome recorded') and (not case_id or c.case_id==case_id) and (not status or t.status==status) and (not due_on_or_before or t.due_date<=due_on_or_before)],key=lambda t:(t.due_date,t.id))


from app.core.security import require_admin
from app.schemas.mutations import FollowUpInput,FollowUpPatch
from app.services.case_mutations import create_task,complete_task


@router.post('/follow-ups',response_model=FollowUpWithCase,status_code=201,dependencies=[Depends(require_admin)])
def create_followup(body: FollowUpInput,db: DB):
    return create_task(db,body)


@router.patch('/follow-ups/{task_id}',response_model=FollowUpWithCase,dependencies=[Depends(require_admin)])
def complete_followup(task_id: str,body: FollowUpPatch,db: DB):
    return complete_task(db,task_id,body)
