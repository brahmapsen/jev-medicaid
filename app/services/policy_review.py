"""Explicit review/versioning with source revalidation and transactional audits."""
from datetime import datetime,timezone
import json
from fastapi import HTTPException
from sqlalchemy import func,select,text
from sqlalchemy.orm import Session
from app.db.models import Case,PolicyDocument,RuleVersion
from app.db.seed import audit
from app.schemas.policies import CandidateProposal,CandidateRule,PolicyPage,PolicyResponse,ReviewInput,VersionInput
from app.services.policy_extractor import validate_candidate


def candidate_from_row(row: RuleVersion) -> CandidateRule:
    return CandidateRule.model_validate({**row.data,'ruleId':row.rule_id,'version':row.version,'status':row.status})


def find_rule(session: Session,rule_id: str,version: int | None=None,*,lock=False):
    stmt=select(RuleVersion).where(RuleVersion.rule_id==rule_id)
    if version is not None: stmt=stmt.where(RuleVersion.version==version)
    stmt=stmt.order_by(RuleVersion.version.desc())
    row=session.scalar(stmt.with_for_update() if lock else stmt)
    if row is None: raise HTTPException(404,detail={'code':'rule_not_found','message':'Rule/version not found.'})
    return row


def find_policy(session: Session,policy_id: str):
    row=session.get(PolicyDocument,policy_id)
    if row is None: raise HTTPException(404,detail={'code':'policy_not_found','message':'Policy document not found.'})
    return row


def policy_response(session: Session,row: PolicyDocument) -> PolicyResponse:
    candidates=[candidate_from_row(r) for r in session.scalars(select(RuleVersion).order_by(RuleVersion.rule_id,RuleVersion.version)) if r.data.get('sourceDocumentId')==row.id]
    return PolicyResponse(id=row.id,title=row.title,pages=[PolicyPage.model_validate(p) for p in row.pages],candidates=candidates,details=row.details)


def _lock_rule(session: Session,rule_id: str):
    session.execute(text('SELECT pg_advisory_xact_lock(hashtext(:name))'),{'name':'coveragesignal-rule:'+rule_id})


def review_rule(session: Session,rule_id: str,body: ReviewInput,*,approve: bool):
    _lock_rule(session,rule_id)
    row=find_rule(session,rule_id,body.version,lock=True)
    record=candidate_from_row(row)
    if record.status not in {'draft','needs_review'}:
        raise HTTPException(409,detail={'code':'rule_already_reviewed','message':'Create a new draft version instead of changing a reviewed rule.'})
    if approve:
        if record.status!='draft' or record.needs_review_reasons:
            raise HTTPException(409,detail={'code':'rule_needs_review','message':'Resolve ambiguous/invalid candidates in a new version before approval.'})
        source=find_policy(session,record.source_document_id)
        proposal=CandidateProposal(name=record.name,description=record.description,source_page=record.source_page or 0,source_section=record.source_section,source_passage=record.source_passage,
            effective_date=record.effective_date.isoformat() if record.effective_date else None,condition_json=json.dumps(record.condition),resulting_flag=record.resulting_flag,recommended_action=record.recommended_action,needs_review=False,review_reason=None)
        verified=validate_candidate(proposal,[PolicyPage.model_validate(p) for p in source.pages],source.id,rule_id=rule_id,version=row.version,extraction_status=record.extraction_status,extraction_model=record.extraction_model)
        if verified.status!='draft':
            raise HTTPException(409,detail={'code':'source_validation_failed','message':'Candidate no longer satisfies source/schema checks. Create a corrected version.'})
        reference=session.scalar(select(func.min(Case.reference_date)))
        if reference is None or record.effective_date>reference:
            raise HTTPException(409,detail={'code':'future_activation_unsupported','message':'Seed a demo reference date at or after the effective date. Future scheduled promotion is not supported.'})
        latest=session.scalar(select(func.max(RuleVersion.version)).where(RuleVersion.rule_id==rule_id))
        if body.version!=latest:
            raise HTTPException(409,detail={'code':'stale_rule_version','message':'Only the latest candidate version may be approved.'})
        for previous in session.scalars(select(RuleVersion).where(RuleVersion.rule_id==rule_id,RuleVersion.status=='approved').with_for_update()):
            previous.status='superseded'
            previous.data={**previous.data,'status':'superseded'}
        session.flush()
    record.status='approved' if approve else 'rejected'
    record.reviewer=body.reviewer.strip();record.reviewed_at=datetime.now(timezone.utc)
    if not record.reviewer or not body.review_note.strip():
        raise HTTPException(422,detail={'code':'reviewer_required','message':'Reviewer and review note must be nonblank.'})
    row.status=record.status
    row.data=record.model_dump(mode='json',by_alias=True)
    audit(session,'rule_approved' if approve else 'rule_rejected',{'ruleId':rule_id,'version':row.version,'reviewer':record.reviewer,'reviewNote':body.review_note.strip(),'sourceDocumentId':record.source_document_id})
    session.flush()
    return record


def create_version(session: Session,rule_id: str,body: VersionInput):
    _lock_rule(session,rule_id)
    previous=find_rule(session,rule_id,lock=True)
    if previous.version!=body.base_version:
        raise HTTPException(409,detail={'code':'stale_rule_version','message':'baseVersion must be the latest version.'})
    if not body.reviewer.strip() or not body.review_note.strip():
        raise HTTPException(422,detail={'code':'reviewer_required','message':'Reviewer and review note must be nonblank.'})
    old=candidate_from_row(previous); policy=find_policy(session,old.source_document_id)
    record=validate_candidate(body.candidate,[PolicyPage.model_validate(p) for p in policy.pages],policy.id,rule_id=rule_id,version=previous.version+1,extraction_status='human_revision',extraction_model=None)
    from datetime import date
    session.add(RuleVersion(rule_id=rule_id,version=record.version,status=record.status,effective_date=record.effective_date or date(1970,1,1),data=record.model_dump(mode='json',by_alias=True)))
    audit(session,'rule_version_created',{'ruleId':rule_id,'baseVersion':body.base_version,'version':record.version,'reviewer':body.reviewer.strip(),'reviewNote':body.review_note.strip()})
    session.flush()
    return record
