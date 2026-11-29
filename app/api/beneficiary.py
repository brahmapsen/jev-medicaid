from fastapi import APIRouter,Depends
from app.api.cases import DB
from app.core.security import require_admin
from app.schemas.cases import Message,RenewalCase
from app.schemas.mutations import MessageInput
from app.services.case_assessment import find_case,project_case
from app.services.case_mutations import send_message

router=APIRouter(prefix='/api/v1/beneficiary',tags=['Fictional beneficiary portal'])


@router.get('/{case_id}/renewal',response_model=RenewalCase,response_model_exclude_none=True)
def renewal(case_id: str,db: DB):
    return project_case(db,find_case(db,case_id))


@router.get('/{case_id}/messages',response_model=list[Message])
def messages(case_id: str,db: DB):
    return project_case(db,find_case(db,case_id)).messages


@router.post('/{case_id}/messages',response_model=Message,status_code=201,dependencies=[Depends(require_admin)])
def message(case_id: str,body: MessageInput,db: DB):
    return send_message(db,case_id,body)
