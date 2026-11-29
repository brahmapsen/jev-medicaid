from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from typing import Literal
from app.core.security import require_admin
from app.db.models import RuleVersion
from app.schemas.policies import CandidateRule,ReviewInput,RuleHistory,VersionInput
from app.services.policy_review import candidate_from_row,find_rule,review_rule,create_version
from app.api.cases import DB
from app.schemas.cases import EvaluateInput
from app.schemas.rules import AssessmentResult
from app.services.case_assessment import calculate,find_case

router=APIRouter(prefix='/api/v1/rules',tags=['Rules'])


@router.post('/evaluate',response_model=AssessmentResult)
def evaluate(body: EvaluateInput,db: DB):
    return calculate(db,find_case(db,body.case_id),body.reference_date)[1]


@router.get('',response_model=list[CandidateRule])
def list_rules(db: DB,status: Literal['draft','needs_review','approved','rejected','superseded'] | None=None,jurisdiction: str | None=None,program: str | None=None):
    stmt=select(RuleVersion).order_by(RuleVersion.rule_id,RuleVersion.version)
    if status: stmt=stmt.where(RuleVersion.status==status)
    return [candidate for row in db.scalars(stmt) if (candidate:=candidate_from_row(row)) and (not jurisdiction or candidate.jurisdiction==jurisdiction) and (not program or candidate.program==program)]


@router.get('/{rule_id}',response_model=RuleHistory)
def rule_history(rule_id: str,db: DB):
    find_rule(db,rule_id)
    return RuleHistory(rule_id=rule_id,versions=[candidate_from_row(row) for row in db.scalars(select(RuleVersion).where(RuleVersion.rule_id==rule_id).order_by(RuleVersion.version))])


@router.post('/{rule_id}/approve',response_model=CandidateRule,dependencies=[Depends(require_admin)])
def approve(rule_id: str,body: ReviewInput,db: DB):
    return review_rule(db,rule_id,body,approve=True)


@router.post('/{rule_id}/reject',response_model=CandidateRule,dependencies=[Depends(require_admin)])
def reject(rule_id: str,body: ReviewInput,db: DB):
    return review_rule(db,rule_id,body,approve=False)


@router.post('/{rule_id}/versions',response_model=CandidateRule,status_code=201,dependencies=[Depends(require_admin)])
def version(rule_id: str,body: VersionInput,db: DB):
    return create_version(db,rule_id,body)
