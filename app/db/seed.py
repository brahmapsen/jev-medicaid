"""Deterministic fictional seed; never touches another application's tables."""
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session
from app.db.models import Assessment, Case, CaseEvent, FollowUpTask, PolicyDocument, RuleVersion
from app.schemas.cases import RenewalCase
from app.schemas.rules import Rule

SEED_VERSION = "frontend-v1-facts-v1"
POLICY_ID = "DEMO-WORKFLOW-POLICY"
NAMES = ['Alex Morgan', 'Jamie Ellis', 'Taylor Reed', 'Jordan Avery', 'Casey Lane', 'Riley Brooks', 'Drew Parker', 'Quinn Hayes', 'Robin Wells', 'Skyler Blake', 'Avery Quinn', 'Charlie Rowan', 'Emery Sage', 'Finley Blair', 'Harper Jules', 'Indigo Reese', 'Jules Camden', 'Kai Emerson', 'Logan Ash', 'Marley Devon', 'Noel Sawyer', 'Oakley Remy', 'Parker Hollis', 'Reese Linden', 'Sage Cameron', 'Tatum Arden', 'Val Rowan', 'Winter Bailey', 'Wren Dallas', 'Shay Kendall', 'River Monroe', 'Eden Riley']
DEFINITIONS = [
    ('Income verification', 'This fictional case needs updated income information noted in its renewal checklist.'),
    ('Residency verification', 'The demo caseworker requested confirmation of the residency information for this case.'),
    ('Household information', 'The household details recorded for this fictional renewal need review.'),
    ('Additional case information', 'This case has a specific outstanding information request from the demo caseworker.'),
]


def seed_records(reference: date) -> list[dict]:
    day = lambda n: (reference + timedelta(days=n)).isoformat()
    records = []
    for i, name in enumerate(NAMES):
        cid = f"CASE-{i + 1:03}"
        offset = [5, 18, 12, 42, 28][i] if i < 5 else [-3, 8, 21, 35, 48, 60, 14, 26][i % 8]
        complete = i % 6 == 3
        indices = [0, 2] if i == 0 else [1] if i == 1 else [2] if i == 2 else [0, 1] if i % 4 == 0 else [i % 4]
        docs = []
        for j, d in enumerate(indices):
            doc = dict(id=f"{cid}-DOC-{j+1}", name=DEFINITIONS[d][0], reason=DEFINITIONS[d][1],
                status="Accepted" if complete else "Requested" if i == 0 and j == 0 else "Submitted" if i == 4 else "Required")
            if i == 0 and j == 0: doc['requestedAt'] = f"{day(-2)}T10:00:00Z"
            if i == 4: doc['metadata'] = dict(filename='fictional-household-example.pdf', size=1200, type='application/pdf', submittedAt=f"{day(-1)}T15:00:00Z")
            docs.append(doc)
        outreach_text = 'Please provide a fictional income verification example so we can prepare your renewal.'
        events = [dict(id=f"{cid}-EVENT-1", caseId=cid, actor='System', type='Case reviewed', description='Synthetic renewal case created and requirements reviewed for this demo.', timestamp=f"{day(-3)}T09:00:00Z")]
        if i == 0: events.append(dict(id=f"{cid}-EVENT-2", caseId=cid, actor='Care worker', type='Document requested', description='Income verification requested using an in-app demo message.', timestamp=f"{day(-2)}T10:00:00Z"))
        if i == 4: events.append(dict(id=f"{cid}-EVENT-2", caseId=cid, actor='Beneficiary', type='Beneficiary submitted document', description='Fictional document metadata submitted for review.', timestamp=f"{day(-1)}T15:00:00Z"))
        messages = [dict(id=f"{cid}-MSG-1", actor='Care worker', text=outreach_text, timestamp=f"{day(-2)}T10:00:00Z")] if i == 0 else [dict(id=f"{cid}-MSG-1", actor='Care worker', text='Please review your household information and reply here using fictional demo content.', timestamp=f"{day(-1)}T11:00:00Z")] if i == 2 else []
        record = dict(caseId=cid, beneficiaryId=f"DEMO-{1001+i}", beneficiaryName=f"{name} (fictional)", renewalDueDate=day(offset),
            renewalStatus='In review' if complete else 'Awaiting beneficiary' if i == 0 else 'Documents received' if i == 4 else 'In progress',
            assignedCaseworker=['Sam Carter', 'Morgan Lee', 'Ari Bennett'][i % 3] + ' (demo)', preferredContactMethod='In-app message' if i % 2 == 0 else 'Phone',
            documentationRequirements=docs, documentRequests=[dict(id=f"{cid}-REQ-1", requirementId=docs[0]['id'], message=outreach_text, createdAt=f"{day(-2)}T10:00:00Z", status='Pending')] if i == 0 else [],
            followUps=[] if complete or i == 4 else [dict(id=f"{cid}-FOLLOW-1", title='Check household information response' if i == 2 else 'Discuss renewal requirements', dueDate=day(0 if i < 3 else 2), status='Pending')],
            messages=messages, activityHistory=events, workflowStage=4 if complete else 2 if i == 0 else 3 if i == 4 else 1,
            priority='Low', priorityReasons=[], householdSize=1+i%5, incomeCurrent=2100 if i == 2 else 1800, incomePrevious=1800,
            householdChanged=i == 2, conflictingInformation=True if i == 6 else None, program='Medicaid renewal demo', jurisdiction='DEMO',
            referenceDate=reference.isoformat(), outreachHistory=[dict(sentAt=f"{day(-10)}T10:00:00Z", responseAt=None)] if i == 7 else [])
        # Validate frontend-compatible structure; outreach is a private facts extension.
        RenewalCase.model_validate({k:v for k,v in record.items() if k != 'outreachHistory'})
        records.append(record)
    return records


def demo_rules() -> list[Rule]:
    leaf = lambda f,o,v=None,**kw: dict(fact=f, operator=o, value=v, **kw)
    upcoming = lambda n: {"all": [leaf('renewalDueDate','days_until',0,comparison='gte'),leaf('renewalDueDate','days_until',n,comparison='lte'),leaf('renewalComplete','eq',False)]}
    definitions = [
        ('DUE-30','Deadline within 30 days', upcoming(30),'deadline_30_days','Review the renewal checklist.'),
        ('DUE-7','Deadline within 7 days', upcoming(7),'deadline_7_days','Contact the beneficiary about the approaching deadline.'),
        ('MISSING-DOCS','Required documentation missing',leaf('missingDocumentCount','gt',0),'missing_documents','Request missing documentation.'),
        ('INCOME-CHANGE','Income changed',leaf('incomeChanged','eq',True),'income_changed','Verify the reported income change.'),
        ('HOUSEHOLD-CHANGE','Household changed',leaf('householdChanged','eq',True),'household_changed','Review updated household information.'),
        ('CONFLICT','Conflicting information',leaf('conflictingInformation','eq',True),'conflicting_information','Verify conflicting information with a specialist.'),
        ('NO-RESPONSE','No response after seven days',leaf('noOutreachResponse','eq',True),'outreach_unanswered','Follow up on unanswered outreach.'),
        ('OVERDUE','Deadline passed without completion',{'all':[leaf('renewalDueDate','days_until',0,comparison='lt'),leaf('renewalComplete','eq',False)]},'deadline_passed','Escalate overdue renewal preparation for human review.'),
    ]
    return [Rule(rule_id=f'DEMO-{rid}',name=name,description=f'Illustrative workflow rule: {name}. Not authoritative Medicaid policy.',effective_date=date(2020,1,1),version=1,
        source_document_id=POLICY_ID,source_page=1,source_section=rid,source_passage=f'{name}: {action}',condition=cond,resulting_flag=flag,recommended_action=action,status='approved',reviewer='built-in illustrative demo fixture',reviewed_at=datetime(2020,1,1,tzinfo=timezone.utc))
        for rid,name,cond,flag,action in definitions]


def audit(session: Session, action: str, payload: dict, case_id: str | None = None, *, actor: str = "System"):
    from app.core.observability import request_id
    session.add(CaseEvent(id=str(uuid4()),case_id=case_id,kind='audit',actor=actor,timestamp=datetime.now(timezone.utc),payload={'action':action,'requestId':request_id.get(),**payload}))


def seed_database(session: Session, reference: date, *, reset: bool = False):
    # Serialize explicit seed/reset operations; take exclusive table lock to avoid racing assessments.
    table = session.get_bind().dialect.identifier_preparer.quote_schema(session.get_bind().get_execution_options()['schema_translate_map']['coveragesignal'])
    session.execute(text(f'LOCK TABLE {table}.cases IN EXCLUSIVE MODE'))
    existing = list(session.scalars(select(Case)))
    if existing and not reset:
        raise ValueError('Cases already exist; use the explicit reset command.')
    allowed = {f'CASE-{i:03}' for i in range(1,33)}
    if any(c.id not in allowed or c.seed_version != SEED_VERSION for c in existing):
        raise ValueError('Reset refused: unexpected records or seed version in CoverageSignal schema.')
    if reset:
        session.execute(delete(Assessment).where(Assessment.case_id.in_(allowed)))
        session.execute(delete(FollowUpTask).where(FollowUpTask.case_id.in_(allowed)))
        session.execute(delete(CaseEvent).where(CaseEvent.case_id.in_(allowed),CaseEvent.kind != 'audit'))
        session.execute(delete(Case).where(Case.id.in_(allowed)))
        session.flush()
    rules = demo_rules()
    if session.get(PolicyDocument, POLICY_ID) is None:
        session.add(PolicyDocument(id=POLICY_ID,title='FICTIONAL illustrative workflow policy — not state Medicaid policy',pages=[{'page':1,'text':'\n'.join(r.source_passage for r in rules)}],fictional=True))
    for r in rules:
        # Never overwrite a reviewed/versioned rule on reset.
        if session.get(RuleVersion,(r.rule_id,r.version)) is None:
            session.add(RuleVersion(rule_id=r.rule_id,version=r.version,status=r.status,effective_date=r.effective_date,data=r.model_dump(mode='json',by_alias=True)))
    for record in seed_records(reference):
        tasks = record.pop('followUps'); events = record.pop('activityHistory'); messages = record.pop('messages')
        row = Case(id=record['caseId'],beneficiary_id=record['beneficiaryId'],beneficiary_name=record['beneficiaryName'],renewal_due_date=date.fromisoformat(record['renewalDueDate']),renewal_status=record['renewalStatus'],assigned_caseworker=record['assignedCaseworker'],reference_date=reference,seed_version=SEED_VERSION,data=record)
        session.add(row)
        session.flush()  # parent exists before independent mapped FK children
        for t in tasks:
            session.add(FollowUpTask(id=t['id'],case_id=row.id,title=t['title'],due_date=date.fromisoformat(t['dueDate']),status=t['status']))
        for e in events:
            session.add(CaseEvent(id=e['id'],case_id=row.id,kind='activity',actor=e['actor'],timestamp=datetime.fromisoformat(e['timestamp'].replace('Z','+00:00')),payload=e))
        for m in messages:
            session.add(CaseEvent(id=m['id'],case_id=row.id,kind='message',actor=m['actor'],timestamp=datetime.fromisoformat(m['timestamp'].replace('Z','+00:00')),payload=m))
    audit(session,'demo_reset' if reset else 'demo_seed',{'referenceDate':reference.isoformat(),'seedVersion':SEED_VERSION,'caseCount':32})
    session.flush()
