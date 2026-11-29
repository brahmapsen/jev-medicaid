"""Transactional demo mutations. Callers commit changes and audit entries together."""
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import CaseEvent,FollowUpTask
from app.db.seed import audit
from app.schemas.cases import ActivityEvent,Message,FollowUpWithCase
from app.services.case_assessment import OUTSTANDING,find_case,project_case

STAGES={'Identified':0,'In progress':1,'Awaiting beneficiary':2,'Documents received':3,'In review':4,'Submitted to agency':5,'Outcome recorded':6}


def conflict(message):
    raise HTTPException(409,detail={'code':'invalid_transition','message':message})


def editable(row):
    if row.renewal_status in {'Submitted to agency','Outcome recorded'}:
        conflict('Reopen the demo case to an earlier workflow status before changing its facts or documents.')


def requirement(data,requirement_id):
    value=next((d for d in data['documentationRequirements'] if d['id']==requirement_id),None)
    if value is None: raise HTTPException(404,detail={'code':'requirement_not_found','message':'Documentation requirement not found.'})
    return value


def activity(session,case_id,event_type,description,actor='Care worker'):
    event=ActivityEvent(id=str(uuid4()),case_id=case_id,actor=actor,type=event_type,description=description,timestamp=datetime.now(timezone.utc))
    session.add(CaseEvent(id=event.id,case_id=case_id,kind='activity',actor=actor,timestamp=event.timestamp,payload=event.model_dump(mode='json',by_alias=True)))
    return event


def stored_message(session,case_id,text,actor):
    message=Message(id=str(uuid4()),actor=actor,text=text,timestamp=datetime.now(timezone.utc))
    session.add(CaseEvent(id=message.id,case_id=case_id,kind='message',actor=actor,timestamp=message.timestamp,payload=message.model_dump(mode='json',by_alias=True)))
    return message


def send_message(session,case_id,body):
    row=find_case(session,case_id,lock=True)
    message=stored_message(session,case_id,body.text,body.actor)
    # A beneficiary reply resolves previously unanswered outreach without inventing negative evidence.
    if body.actor=='Beneficiary':
        data=deepcopy(row.data)
        for event in data.get('outreachHistory',[]):
            if event.get('responseAt') is None: event['responseAt']=message.timestamp.isoformat()
        row.data=data
    activity(session,case_id,'Message sent',body.text,body.actor)
    audit(session,'message_sent',{'messageId':message.id,'textLength':len(body.text),'textSha256':sha256(body.text.encode()).hexdigest()},case_id,actor=body.actor)
    session.flush()
    return message


def request_document(session,case_id,body):
    row=find_case(session,case_id,lock=True);editable(row)
    data=deepcopy(row.data);doc=requirement(data,body.requirement_id)
    if doc['status'] not in OUTSTANDING: conflict('Review existing submitted evidence before requesting it again.')
    previous=doc['status'];now=datetime.now(timezone.utc).isoformat()
    doc.update(status='Requested',requestedAt=now)
    for request in data['documentRequests']:
        if request['requirementId']==doc['id'] and request['status']=='Pending': request['status']='Completed'
    request={'id':str(uuid4()),'requirementId':doc['id'],'message':body.message,'createdAt':now,'status':'Pending'}
    data['documentRequests'].append(request)
    data.setdefault('outreachHistory',[]).append({'sentAt':now,'responseAt':None})
    data['workflowStage']=2;row.renewal_status='Awaiting beneficiary';row.data=data
    stored_message(session,case_id,body.message,'Care worker')
    activity(session,case_id,'Document requested',f"{doc['name']} requested. Message: {body.message}")
    audit(session,'document_requested',{'requirementId':doc['id'],'requestId':request['id'],'before':previous,'after':'Requested'},case_id,actor='Care worker')
    session.flush()
    return project_case(session,row)


def review_document(session,case_id,requirement_id,body):
    row=find_case(session,case_id,lock=True);editable(row)
    data=deepcopy(row.data);doc=requirement(data,requirement_id)
    if doc['status'] not in {'Submitted','Under Review'}: conflict('Only submitted documents can be reviewed.')
    previous=doc['status'];doc.update(status=body.status,reviewNote=body.note)
    if body.status=='Needs Correction':
        now=datetime.now(timezone.utc).isoformat();doc['requestedAt']=now
        row.renewal_status='Awaiting beneficiary';data['workflowStage']=2
        for request in data['documentRequests']:
            if request['requirementId']==doc['id'] and request['status']=='Pending': request['status']='Completed'
        data['documentRequests'].append({'id':str(uuid4()),'requirementId':doc['id'],'message':body.note,'createdAt':now,'status':'Pending'})
        data.setdefault('outreachHistory',[]).append({'sentAt':now,'responseAt':None})
        stored_message(session,case_id,f"{doc['name']} needs correction: {body.note}",'Care worker')
    elif all(d['status']=='Accepted' for d in data['documentationRequirements']):
        row.renewal_status='In review';data['workflowStage']=4
    row.data=data
    activity(session,case_id,'Document reviewed',f"{doc['name']} marked {body.status}. {body.note}")
    audit(session,'document_reviewed',{'requirementId':doc['id'],'before':previous,'after':body.status},case_id,actor='Care worker')
    session.flush()
    return project_case(session,row)


def note_case(session,case_id,note):
    find_case(session,case_id,lock=True)
    event=activity(session,case_id,'Case note added',note)
    audit(session,'case_note_added',{'activityId':event.id,'textSha256':sha256(note.encode()).hexdigest()},case_id,actor='Care worker')
    session.flush();return event


def mark_reviewed(session,case_id):
    find_case(session,case_id,lock=True)
    event=activity(session,case_id,'Case reviewed','Case details and renewal requirements reviewed.')
    audit(session,'case_reviewed',{'activityId':event.id},case_id,actor='Care worker')
    session.flush();return event


def update_status(session,case_id,body):
    row=find_case(session,case_id,lock=True);data=deepcopy(row.data)
    missing=any(d['status'] in OUTSTANDING for d in data['documentationRequirements'])
    accepted=all(d['status']=='Accepted' for d in data['documentationRequirements'])
    if body.status in {'Documents received','In review','Submitted to agency','Outcome recorded'} and missing:
        conflict('Resolve outstanding documentation before advancing to this status.')
    if body.status in {'Submitted to agency','Outcome recorded'} and not accepted:
        conflict('A caseworker must accept all case-specific documents first.')
    if body.status=='Outcome recorded' and row.renewal_status!='Submitted to agency':
        conflict('Record submission to the agency before recording an outcome.')
    previous=row.renewal_status;row.renewal_status=body.status;data['workflowStage']=STAGES[body.status];row.data=data
    activity(session,case_id,'Case status updated',f'{body.status}. {body.note} No eligibility determination is made by this demo.')
    audit(session,'case_status_updated',{'before':previous,'after':body.status},case_id,actor='Care worker')
    session.flush();return project_case(session,row)


def patch_facts(session,case_id,body):
    row=find_case(session,case_id,lock=True);editable(row);data=deepcopy(row.data)
    changes=body.model_dump(exclude_unset=True,by_alias=True,mode='json')
    changes={k:v for k,v in changes.items() if k not in {'fictional','note'}}
    if not changes: raise HTTPException(422,detail={'code':'empty_patch','message':'Supply at least one fictional fact to update.'})
    if changes.get('renewalDueDate',True) is None:
        raise HTTPException(422,detail={'code':'deadline_required','message':'Renewal deadline cannot be null.'})
    before={k:row.renewal_due_date.isoformat() if k=='renewalDueDate' else data.get(k) for k in changes}
    if 'renewalDueDate' in changes:
        from datetime import date
        row.renewal_due_date=date.fromisoformat(changes['renewalDueDate'])
    data.update(changes);row.data=data
    activity(session,case_id,'Case note added',f'Fictional case facts updated. {body.note}')
    audit(session,'case_facts_updated',{'before':before,'after':changes},case_id,actor='Care worker')
    session.flush();return project_case(session,row)


def task_response(task,row):
    return FollowUpWithCase(id=task.id,case_id=row.id,beneficiary_name=row.beneficiary_name,title=task.title,due_date=task.due_date,status=task.status,note=task.note,completed_at=task.completed_at)


def create_task(session,body):
    row=find_case(session,body.case_id,lock=True)
    task=FollowUpTask(id=str(uuid4()),case_id=row.id,title=body.title,due_date=body.due_date,status='Pending')
    session.add(task)
    activity(session,row.id,'Follow-up created',f'{body.title}; due {body.due_date}.')
    audit(session,'follow_up_created',{'taskId':task.id,'dueDate':body.due_date.isoformat(),'status':'Pending'},row.id,actor='Care worker')
    session.flush();return task_response(task,row)


def complete_task(session,task_id,body):
    case_id=session.scalar(select(FollowUpTask.case_id).where(FollowUpTask.id==task_id))
    if case_id is None: raise HTTPException(404,detail={'code':'task_not_found','message':'Follow-up task not found.'})
    row=find_case(session,case_id,lock=True)
    task=session.scalar(select(FollowUpTask).where(FollowUpTask.id==task_id).with_for_update())
    if task is None: raise HTTPException(404,detail={'code':'task_not_found','message':'Follow-up task not found.'})
    if task.status=='Completed': conflict('This follow-up is already complete.')
    task.status='Completed';task.note=body.note;task.completed_at=datetime.now(timezone.utc)
    activity(session,case_id,'Follow-up completed',f'{task.title}. {body.note}')
    audit(session,'follow_up_completed',{'taskId':task.id,'before':'Pending','after':'Completed'},case_id,actor='Care worker')
    session.flush();return task_response(task,row)
