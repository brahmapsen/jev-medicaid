from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from app.api.cases import DB
from app.core.security import require_admin
from app.db.models import Case
from app.db.seed import seed_database
from app.schemas.cases import DemoStatus, ResetInput
from app.schemas.system import HealthResponse,ReadyResponse
from app.schemas.cases import DemoStateResponse

router=APIRouter(tags=['System'])


@router.get('/health',response_model=HealthResponse)
def health():
    return HealthResponse()


@router.get('/api/v1/demo/status',response_model=DemoStatus)
def demo_status(db: DB,request: Request):
    rows=list(db.scalars(select(Case)))
    dates={r.reference_date for r in rows}; versions={r.seed_version for r in rows}
    if len(dates)>1 or len(versions)>1:
        from fastapi import HTTPException
        raise HTTPException(409,detail={'code':'inconsistent_seed','message':'Synthetic case batch metadata is inconsistent.'})
    return DemoStatus(reference_date=next(iter(dates),None),seed_version=next(iter(versions),None),case_count=len(rows),providers={name: ('deterministic_mock' if mode=='deterministic_mock' else 'configured_not_verified' if mode=='live' and key else 'not_evaluated') for name,mode,key in [('jev',request.app.state.settings.jev_mode,bool(request.app.state.settings.typesafe_api_key.get_secret_value())),('openai',request.app.state.settings.openai_mode,bool(request.app.state.settings.openai_api_key.get_secret_value()))]})


@router.post('/api/v1/demo/reset',response_model=DemoStatus,dependencies=[Depends(require_admin)])
def reset(body: ResetInput,request: Request,db: DB):
    if not request.app.state.settings.enable_demo_reset:
        raise HTTPException(403,detail={"code":"reset_disabled","message":"Demo reset is disabled in this environment."})
    try:
        seed_database(db,body.reference_date or request.app.state.settings.demo_reference_date,reset=True)
    except ValueError as exc:
        raise HTTPException(409,detail={"code":"reset_refused","message":str(exc)}) from exc
    return demo_status(db,request)


@router.get('/ready',response_model=ReadyResponse)
def ready(db: DB,request: Request):
    from pathlib import Path
    from sqlalchemy import text
    schema=request.app.state.settings.db_schema
    quoted=db.get_bind().dialect.identifier_preparer.quote_schema(schema)
    applied=set(db.scalars(text(f'SELECT version FROM {quoted}._migrations')))
    expected={p.name for p in (Path(__file__).resolve().parents[2]/'db/migrations').glob('*.sql')}
    if not expected<=applied:
        raise HTTPException(503,detail={'code':'migration_required','message':'Apply all CoverageSignal migrations before readiness.'})
    count=len(list(db.scalars(select(Case.id))))
    if count!=32:
        raise HTTPException(503,detail={'code':'seed_required','message':'Explicitly seed the 32 fictional demo cases.'})
    return {'status':'ready','database':'available','caseCount':count,'demoOnly':True}


@router.get('/api/v1/demo/state',response_model=DemoStateResponse,response_model_exclude_none=True)
def demo_state(db: DB):
    from app.services.dashboard import all_cases,reference_date
    cases=all_cases(db)
    if not cases:
        raise HTTPException(409,detail={'code':'demo_unseeded','message':'Seed the fictional cases explicitly before requesting demo state.'})
    return {'version':1,'referenceDate':reference_date(cases),'cases':[c.model_dump(mode='json',by_alias=True,exclude_none=True) for c in cases]}
