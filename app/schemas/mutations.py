from datetime import date
from typing import Annotated,Literal
from pydantic import Field,StringConstraints
from app.schemas.base import APIModel
from app.schemas.cases import RenewalStatus

Text=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=2000)]
Identifier=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=100)]


class NoteInput(APIModel):
    note: Text


class StatusInput(APIModel):
    status: RenewalStatus
    note: Text


class DocumentRequestInput(APIModel):
    requirement_id: Identifier
    message: Text


class DocumentReviewInput(APIModel):
    status: Literal['Under Review','Accepted','Needs Correction']
    note: Text


class FollowUpInput(APIModel):
    case_id: Identifier
    title: Text
    due_date: date


class FollowUpPatch(APIModel):
    status: Literal['Completed']
    note: Text


class MessageInput(APIModel):
    fictional: Literal[True]
    actor: Literal['Care worker','Beneficiary'] = 'Beneficiary'
    text: Text


class FactsPatch(APIModel):
    fictional: Literal[True]
    note: Text
    income_current: int | None = Field(default=None,ge=0)
    household_size: int | None = Field(default=None,ge=1,le=30)
    household_changed: bool | None = None
    conflicting_information: bool | None = None
    # A demo-only date adjustment supports reproducible future/deadline examples.
    renewal_due_date: date | None = None
