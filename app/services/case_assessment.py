from datetime import date, datetime, timezone
from uuid import uuid4
from pathlib import Path
from pydantic import Field, model_validator
from app.schemas.base import APIModel
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Assessment, Case, CaseEvent, FollowUpTask, RuleVersion
from app.db.seed import audit
from app.schemas.cases import RenewalCase
from app.schemas.rules import AssessmentResult, Rule
from app.services.rules_engine import evaluate_rules

OUTSTANDING = {'Required','Requested','Needs Correction'}
class PriorityPolicy(APIModel):
    version: str
    urgent_days: int = Field(ge=0)
    near_days: int = Field(ge=0)
    upcoming_days: int = Field(ge=0)
    multiple_missing_documents: int = Field(ge=1)
    outreach_response_days: int = Field(ge=1)

    @model_validator(mode="after")
    def ordered(self):
        if not self.urgent_days <= self.near_days <= self.upcoming_days:
            raise ValueError("Priority day thresholds must be ordered")
        return self


PRIORITY_POLICY = PriorityPolicy.model_validate_json((Path(__file__).resolve().parents[1]/'data/priority_policy.json').read_text())
POLICY_VERSION = PRIORITY_POLICY.version


def find_case(session: Session, case_id: str, *, lock: bool = False) -> Case:
    stmt = select(Case).where(Case.id == case_id)
    row = session.scalar(stmt.with_for_update() if lock else stmt)
    if row is None:
        raise HTTPException(404, detail={'code':'case_not_found','message':'Synthetic renewal case not found.'})
    return row


_UNSET=object()


def case_data(session: Session, row: Case, *, tasks=None, events=None, latest_assessment_id=_UNSET) -> dict:
    data = {k:v for k,v in row.data.items() if k not in {'outreachHistory','documentEvidence'}}
    data.update(caseId=row.id,beneficiaryId=row.beneficiary_id,beneficiaryName=row.beneficiary_name,renewalDueDate=row.renewal_due_date.isoformat(),renewalStatus=row.renewal_status,assignedCaseworker=row.assigned_caseworker,referenceDate=row.reference_date.isoformat())
    data['followUps'] = [dict(id=t.id,title=t.title,dueDate=t.due_date.isoformat(),status=t.status,note=t.note,completedAt=t.completed_at) for t in (tasks if tasks is not None else session.scalars(select(FollowUpTask).where(FollowUpTask.case_id == row.id).order_by(FollowUpTask.id)))]
    if events is None:
        events = list(session.scalars(select(CaseEvent).where(CaseEvent.case_id == row.id,CaseEvent.kind.in_(['activity','message'])).order_by(CaseEvent.timestamp,CaseEvent.id)))
    data['activityHistory'] = [e.payload for e in events if e.kind == 'activity']
    data['messages'] = [e.payload for e in events if e.kind == 'message']
    data['latestAssessmentId'] = latest_assessment_id if latest_assessment_id is not _UNSET else session.scalar(select(Assessment.id).where(Assessment.case_id == row.id).order_by(Assessment.evaluated_at.desc(),Assessment.id.desc()).limit(1))
    return data


def facts_for(data: dict, outreach: list, reference: date) -> dict:
    current, previous = data.get('incomeCurrent'),data.get('incomePrevious')
    response_flags = []
    for event in outreach:
        try:
            sent = datetime.fromisoformat(event['sentAt'].replace('Z','+00:00')).date()
            if 'responseAt' not in event:
                response_flags.append(None)
            else:
                response_flags.append((reference-sent).days >= PRIORITY_POLICY.outreach_response_days and event['responseAt'] is None)
        except (ValueError,KeyError,TypeError):
            response_flags.append(None)
    no_response = True if True in response_flags else None if not response_flags or None in response_flags else False
    return dict(renewalDueDate=data['renewalDueDate'],missingDocumentCount=sum(d['status'] in OUTSTANDING for d in data['documentationRequirements']),
        pendingFollowUpCount=sum(t['status']=='Pending' for t in data['followUps']),incomeChanged=None if current is None or previous is None else current != previous,
        householdChanged=data.get('householdChanged'),conflictingInformation=data.get('conflictingInformation'),noOutreachResponse=no_response,
        renewalComplete=data['renewalStatus']=='Outcome recorded')


def priority_for(data: dict, facts: dict, reference: date):
    if data['renewalStatus'] in {'Outcome recorded','Submitted to agency'}:
        return 'Low',['Case management outcome has been recorded.' if data['renewalStatus']=='Outcome recorded' else 'Submitted for agency review; monitor official correspondence.']
    days=(date.fromisoformat(data['renewalDueDate'])-reference).days
    missing,pending=facts['missingDocumentCount'],facts['pendingFollowUpCount']
    reasons=[f'Renewal date passed {abs(days)} days ago.' if days < 0 else f'Renewal due in {days} days.']
    if missing: reasons.append(f'{missing} outstanding documentation requirement' + ('s.' if missing != 1 else '.'))
    if pending: reasons.append(f'{pending} follow-up' + ('s pending.' if pending != 1 else ' pending.'))
    priority='High' if days<0 or (days<=PRIORITY_POLICY.urgent_days and (missing or pending)) or (days<=PRIORITY_POLICY.near_days and missing and pending) else 'Medium' if days<=PRIORITY_POLICY.near_days or (days<=PRIORITY_POLICY.upcoming_days and (missing or pending)) or missing>=PRIORITY_POLICY.multiple_missing_documents else 'Low'
    if not missing and not pending: reasons.append('No outstanding documents or follow-ups.')
    return priority,reasons


def approved_rules(session: Session) -> list[Rule]:
    result=[]
    for row in session.scalars(select(RuleVersion).where(RuleVersion.status=='approved')):
        # SQL scalar approval/effective fields are authoritative; JSON cannot bypass them.
        allowed={field.alias or name for name,field in Rule.model_fields.items()}
        result.append(Rule.model_validate({**{k:v for k,v in row.data.items() if k in allowed},'ruleId':row.rule_id,'version':row.version,'status':row.status,'effectiveDate':row.effective_date.isoformat()}))
    return result


def calculate(session: Session, row: Case, reference: date | None = None, *, case_snapshot=None, rules=None) -> tuple[dict, AssessmentResult]:
    data=case_snapshot if case_snapshot is not None else case_data(session,row); reference=reference or row.reference_date
    facts=facts_for(data,row.data.get('outreachHistory',[]),reference)
    results=evaluate_rules(approved_rules(session) if rules is None else rules,facts,reference,data['jurisdiction'],data['program'])
    priority,reasons=priority_for(data,facts,reference)
    matched=[r for r in results if r.status=='matched']
    missing=[d['name'] for d in data['documentationRequirements'] if d['status'] in OUTSTANDING]
    missing+=sorted({f for r in results for f in r.missing_facts})
    result=AssessmentResult(case_id=row.id,reference_date=reference,evaluated_at=datetime.now(timezone.utc),input_facts={**facts, "priorityPolicy": PRIORITY_POLICY.model_dump(mode="json",by_alias=True)},rule_results=results,
        missing_evidence=missing,conflicting_evidence=['conflictingInformation'] if facts['conflictingInformation'] is True else [],risk_flags=[r.resulting_flag for r in matched],
        priority=priority,priority_reasons=reasons,priority_policy_version=POLICY_VERSION,recommended_actions=list(dict.fromkeys(r.recommended_action for r in matched)),
        workflow_trace=['load_case','evaluate_approved_rules','calculate_workflow_priority'],explanation=' '.join(r.explanation for r in matched) or 'No approved illustrative workflow rules matched. No eligibility determination is made.')
    data.update(priority=priority,priorityReasons=reasons,riskFlags=result.risk_flags)
    return data,result


def project_case(session: Session,row: Case) -> RenewalCase:
    return RenewalCase.model_validate(calculate(session,row)[0])


def persist_assessment(session: Session,result: AssessmentResult) -> AssessmentResult:
    result.id=str(uuid4())
    session.add(Assessment(id=result.id,case_id=result.case_id,evaluated_at=result.evaluated_at,data=result.model_dump(mode='json',by_alias=True)))
    audit(session,'case_assessed',{'assessmentId':result.id,'ruleVersions':{r.rule_id:r.version for r in result.rule_results},'workflowVersion':result.workflow_version},result.case_id)
    session.flush()
    return result


def assess_case(session: Session,case_id: str,settings=None,**kwargs) -> AssessmentResult:
    from app.core.config import Settings
    from app.workflows.case_graph import run_case_graph
    return run_case_graph(session,case_id,settings or Settings(_env_file=None),**kwargs)
