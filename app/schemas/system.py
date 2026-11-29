from typing import Literal
from app.schemas.base import APIModel


class HealthResponse(APIModel):
    status: Literal["ok"] = "ok"
    service: str = "CoverageSignal AI"
    stage: Literal[4] = 4
    demo_only: Literal[True] = True


class ReadyResponse(APIModel):
    status: Literal["ready"] = "ready"
    database: Literal["available"] = "available"
    case_count: int
    demo_only: Literal[True] = True
