from datetime import datetime
from fastapi import APIRouter,Depends,Query
from sqlalchemy import select
from app.api.cases import DB
from app.core.security import require_admin
from app.db.models import CaseEvent
from app.schemas.base import APIModel


class AuditRecord(APIModel):
    id: str
    case_id: str | None
    actor: str
    timestamp: datetime
    action: str
    payload: dict

router=APIRouter(prefix='/api/v1/audit',tags=['Audit'],dependencies=[Depends(require_admin)])


@router.get('',response_model=list[AuditRecord])
def audit_records(db: DB,case_id: str | None=Query(None,alias='caseId'),action: str | None=None,limit: int=Query(100,ge=1,le=200),offset: int=Query(0,ge=0)):
    stmt=select(CaseEvent).where(CaseEvent.kind=='audit').order_by(CaseEvent.timestamp.desc(),CaseEvent.id.desc()).limit(limit).offset(offset)
    if case_id: stmt=stmt.where(CaseEvent.case_id==case_id)
    if action: stmt=stmt.where(CaseEvent.payload['action'].astext==action)
    return [AuditRecord(id=r.id,case_id=r.case_id,actor=r.actor,timestamp=r.timestamp,action=r.payload['action'],payload=r.payload) for r in db.scalars(stmt)]
