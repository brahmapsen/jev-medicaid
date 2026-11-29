from datetime import date
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Case,CaseEvent,FollowUpTask,Assessment
from app.schemas.cases import DashboardSummary, RenewalCase
from app.services.case_assessment import OUTSTANDING, POLICY_VERSION, project_case, case_data, calculate, approved_rules


def all_cases(session: Session) -> list[RenewalCase]:
    # Repeatable-read transaction keeps rule/case/task projections consistent.
    from collections import defaultdict
    rows=list(session.scalars(select(Case).order_by(Case.id)))
    if not rows: return []
    ids=[r.id for r in rows];tasks=defaultdict(list);events=defaultdict(list)
    for task in session.scalars(select(FollowUpTask).where(FollowUpTask.case_id.in_(ids)).order_by(FollowUpTask.id)):
        tasks[task.case_id].append(task)
    for event in session.scalars(select(CaseEvent).where(CaseEvent.case_id.in_(ids),CaseEvent.kind.in_(['activity','message'])).order_by(CaseEvent.timestamp,CaseEvent.id)):
        events[event.case_id].append(event)
    latest=dict(session.execute(select(Assessment.case_id,Assessment.id).where(Assessment.case_id.in_(ids)).distinct(Assessment.case_id).order_by(Assessment.case_id,Assessment.evaluated_at.desc(),Assessment.id.desc())).all())
    rules=approved_rules(session)
    return [RenewalCase.model_validate(calculate(session,row,case_snapshot=case_data(session,row,tasks=tasks[row.id],events=events[row.id],latest_assessment_id=latest.get(row.id)),rules=rules)[0]) for row in rows]


def reference_date(cases: list[RenewalCase]) -> date | None:
    dates={c.reference_date for c in cases}
    if len(dates)>1:
        raise HTTPException(409,detail={'code':'inconsistent_reference_date','message':'Case batch has inconsistent demo dates.'})
    return next(iter(dates),None)


def summarize(cases: list[RenewalCase]) -> DashboardSummary:
    ref=reference_date(cases)
    if ref is None:
        raise HTTPException(409,detail={'code':'demo_unseeded','message':'Seed the fictional cases explicitly.'})
    active=[c for c in cases if c.renewal_status!='Outcome recorded']
    due=lambda n: sum(0 <= (c.renewal_due_date-ref).days <= n for c in active)
    high=sum(c.priority=='High' for c in active)
    missing=sum(any(d.status in OUTSTANDING for d in c.documentation_requirements) for c in active)
    return DashboardSummary(active=len(active),high=high,due_soon=due(30),missing=missing,awaiting=sum(c.renewal_status=='Awaiting beneficiary' for c in active),
        distribution=[dict(name=p,value=sum(c.priority==p for c in active)) for p in ['High','Medium','Low']],total_renewal_cases=len(cases),cases_requiring_attention=high,
        dueWithin7Days=due(7),dueWithin30Days=due(30),cases_with_missing_documents=missing,outstanding_follow_up_tasks=sum(t.status=='Pending' for c in active for t in c.follow_ups),
        reference_date=ref,priority_policy_version=POLICY_VERSION)
