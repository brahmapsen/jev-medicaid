"""Bounded fictional file intake, stored in PostgreSQL rather than local disk."""
import base64
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import pymupdf
from PIL import Image,UnidentifiedImageError
from fastapi import HTTPException
from app.db.models import CaseEvent
from app.db.seed import audit
from app.services.case_assessment import OUTSTANDING,find_case,project_case
from app.services.case_mutations import activity,editable,requirement,conflict


def validate_file(content,filename,content_type,settings):
    if not content or len(content)>settings.max_upload_bytes:
        raise HTTPException(413,detail={'code':'file_size','message':'Choose a nonempty fictional file of at most 5 MiB.'})
    if not filename or len(filename)>255 or any(c in filename for c in '/\\') or any(ord(c)<32 for c in filename):
        raise HTTPException(422,detail={'code':'filename','message':'Use a plain filename of at most 255 characters, without paths or control characters.'})
    mime=content_type.partition(';')[0].strip().lower()
    suffix=Path(filename).suffix.lower()
    allowed={'application/pdf':{'.pdf'},'image/png':{'.png'},'image/jpeg':{'.jpg','.jpeg'}}
    if mime not in allowed or suffix not in allowed[mime]:
        raise HTTPException(415,detail={'code':'file_type','message':'Choose a PDF, PNG or JPEG with matching filename and MIME type.'})
    text=''
    try:
        if mime=='application/pdf':
            if not content.startswith(b'%PDF-'): raise ValueError('Invalid PDF signature')
            with pymupdf.open(stream=content,filetype='pdf') as document:
                if document.needs_pass or not len(document) or len(document)>settings.max_policy_pages: raise ValueError('Unsupported encrypted/empty/large PDF')
                for page in document:
                    text+=page.get_text()+'\n'
                    if len(text)>settings.max_policy_characters: raise ValueError('Too much extracted text')
        else:
            expected='PNG' if mime=='image/png' else 'JPEG'
            with Image.open(BytesIO(content)) as image:
                if image.format!=expected or image.width*image.height>10000000: raise ValueError('Invalid or oversized image')
                image.verify()
            with Image.open(BytesIO(content)) as image: image.load()
    except Exception as exc:
        raise HTTPException(422,detail={'code':'invalid_file','message':'The fictional file is corrupt, mismatched, encrypted, or exceeds processing limits.'}) from exc
    return mime,text.strip()


def submit_document(session,case_id,requirement_id,content,filename,content_type,settings):
    mime,text=validate_file(content,filename,content_type,settings)
    row=find_case(session,case_id,lock=True);editable(row)
    data=deepcopy(row.data);doc=requirement(data,requirement_id)
    if doc['status'] not in OUTSTANDING: conflict('This document is already submitted or accepted.')
    previous=doc['status'];now=datetime.now(timezone.utc);upload_id=str(uuid4());digest=sha256(content).hexdigest()
    payload={'requirementId':requirement_id,'filename':filename,'contentType':mime,'size':len(content),'sha256':digest,'contentBase64':base64.b64encode(content).decode('ascii'),'confirmedFictional':True}
    session.add(CaseEvent(id=upload_id,case_id=case_id,kind='document_upload',actor='Beneficiary',timestamp=now,payload=payload))
    doc.update(status='Submitted',metadata={'filename':filename,'size':len(content),'type':mime,'submittedAt':now.isoformat()})
    doc.pop('reviewNote',None)
    data.setdefault('documentEvidence',{})[requirement_id]={'text':text[:12000],'source':'uploaded_pdf_text' if mime=='application/pdf' else 'image_without_ocr','uploadId':upload_id,'sha256':digest,'confirmedFictional':True}
    for request in data['documentRequests']:
        if request['requirementId']==requirement_id: request['status']='Completed'
    if not any(d['status'] in OUTSTANDING for d in data['documentationRequirements']):
        row.renewal_status='Documents received';data['workflowStage']=3
    row.data=data
    activity(session,case_id,'Beneficiary submitted document',f"{doc['name']}: {filename} (fictional file received).",'Beneficiary')
    audit(session,'document_uploaded',{'requirementId':requirement_id,'uploadId':upload_id,'sha256':digest,'size':len(content),'contentType':mime,'before':previous,'after':'Submitted'},case_id,actor='Beneficiary')
    session.flush()
    return project_case(session,row)


def stored_document(session,document_id):
    row=find_case(session,document_id.split('-DOC-')[0])
    evidence=row.data.get('documentEvidence',{}).get(document_id,{})
    upload=session.get(CaseEvent,evidence.get('uploadId')) if evidence.get('uploadId') else None
    if upload is None or upload.kind!='document_upload' or upload.case_id!=row.id or upload.payload['requirementId']!=document_id:
        raise HTTPException(404,detail={'code':'file_not_stored','message':'This demo entry has metadata only or no stored file.'})
    return upload
