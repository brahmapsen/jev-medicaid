from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from app.api import audit, beneficiary, cases, dashboard, documents, followups, policies, rules, system
from app.core.config import Settings, get_settings
from app.db.session import make_engine


def create_app(settings: Settings | None=None) -> FastAPI:
    settings=settings or get_settings()
    if not settings.demo_mode:
        raise RuntimeError('Only synthetic demo mode is supported.')
    if settings.app_environment=='render' and (len(settings.admin_api_key.get_secret_value())<32 or not settings.database_url):
        raise RuntimeError('Render demo requires DATABASE_URL and an ADMIN_API_KEY of at least 32 characters.')
    engine=make_engine(settings) if settings.database_url and settings.database_url.get_secret_value() else None

    @asynccontextmanager
    async def lifespan(app):
        yield
        if engine is not None: engine.dispose()

    app=FastAPI(title='CoverageSignal AI — demo API',version='0.4.0',description='Stage 4: synthetic AI-assisted renewal workflows. No eligibility determinations.',lifespan=lifespan)
    app.state.settings=settings; app.state.engine=engine
    from app.services.jev_classifier import JevClassifier
    from app.services.policy_extractor import PolicyExtractor
    from app.services.explanations import GroundedExplainer
    app.state.classifier=JevClassifier(settings)
    app.state.policy_extractor=PolicyExtractor(settings)
    app.state.explainer=GroundedExplainer(settings)
    from app.core.middleware import RequestMiddleware
    app.add_middleware(RequestMiddleware,max_bytes=settings.max_upload_bytes+65536)
    app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_credentials=False,allow_methods=['GET','POST','PATCH'],allow_headers=['Content-Type','X-Admin-Key'])

    @app.exception_handler(DBAPIError)
    async def database_error(request: Request,exc: DBAPIError):
        sqlstate=getattr(exc.orig,'sqlstate',None)
        if sqlstate == '23505':
            return JSONResponse(status_code=409,content={'detail':{'code':'record_conflict','message':'A concurrent record/version already exists; reload and retry.'}})
        if sqlstate in {'40001','40P01'}:
            return JSONResponse(status_code=409,content={'detail':{'code':'concurrent_change','message':'Concurrent data change; retry the operation.'}})
        return JSONResponse(status_code=503,content={'detail':{'code':'database_unavailable','message':'Database unavailable or migrations not applied.'}})

    for router in [system.router,cases.router,dashboard.router,followups.router,rules.router,policies.router,documents.router,beneficiary.router,audit.router]: app.include_router(router)
    return app


app=create_app()
