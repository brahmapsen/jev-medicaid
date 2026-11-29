from fastapi import APIRouter
from app.api.cases import DB
from app.schemas.cases import DashboardSummary
from app.services.dashboard import all_cases, summarize

router=APIRouter(prefix='/api/v1/dashboard',tags=['Dashboard'])


@router.get('/summary',response_model=DashboardSummary)
def summary(db: DB):
    return summarize(all_cases(db))
