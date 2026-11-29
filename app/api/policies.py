from typing import Annotated
from fastapi import APIRouter,Depends,File,Form,HTTPException,Request,UploadFile
from sqlalchemy import select
from app.api.cases import DB
from app.core.security import require_admin
from app.db.models import PolicyDocument
from app.schemas.policies import PolicyResponse
from app.services.policy_extractor import PolicyInputError
from app.services.policy_review import find_policy,policy_response
from app.workflows.policy_graph import run_policy_graph

router=APIRouter(prefix='/api/v1/policies',tags=['Policy documents'])


@router.post('/upload',response_model=PolicyResponse,status_code=201,dependencies=[Depends(require_admin)])
async def upload_policy(request: Request,db: DB,file: Annotated[UploadFile,File()],title: Annotated[str,Form(min_length=1,max_length=300)],fictional: Annotated[bool,Form()]):
    if not fictional or not title.strip():
        raise HTTPException(422,detail={'code':'fictional_required','message':'Only explicitly fictional documents and nonblank titles are accepted.'})
    try:
        content=await file.read(request.app.state.settings.max_upload_bytes+1)
        # The ingestion service is synchronous; do not run provider I/O in the async event loop.
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(run_policy_graph,db,request.app.state.settings,content=content,filename=file.filename or '',content_type=file.content_type or '',title=title.strip(),extractor=request.app.state.policy_extractor)
    except PolicyInputError as exc:
        raise HTTPException(exc.status_code,detail={'code':'invalid_policy_document','message':str(exc)}) from exc
    finally:
        await file.close()


@router.get('',response_model=list[PolicyResponse])
def list_policies(db: DB):
    return [policy_response(db,row) for row in db.scalars(select(PolicyDocument).order_by(PolicyDocument.id))]


@router.get('/{policy_id}',response_model=PolicyResponse)
def get_policy(policy_id: str,db: DB):
    return policy_response(db,find_policy(db,policy_id))
