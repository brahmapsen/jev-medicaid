from datetime import date, datetime
from typing import Literal
from pydantic import Field
from app.schemas.base import APIModel

Priority = Literal["High", "Medium", "Low"]
RenewalStatus = Literal["Identified", "In progress", "Awaiting beneficiary", "Documents received", "In review", "Submitted to agency", "Outcome recorded"]
DocumentStatus = Literal["Required", "Requested", "Submitted", "Under Review", "Accepted", "Needs Correction"]
TaskStatus = Literal["Pending", "Completed"]
Actor = Literal["Care worker", "Beneficiary", "System"]


class DocumentMetadata(APIModel):
    filename: str
    size: int = Field(gt=0, le=5242880)
    type: Literal["application/pdf", "image/png", "image/jpeg"]
    submitted_at: datetime


class DocumentRequirement(APIModel):
    id: str
    name: str
    reason: str
    status: DocumentStatus
    requested_at: datetime | None = None
    metadata: DocumentMetadata | None = None
    review_note: str | None = None


class DocumentRequest(APIModel):
    id: str
    requirement_id: str
    message: str
    created_at: datetime
    status: TaskStatus


class FollowUp(APIModel):
    id: str
    title: str
    due_date: date
    status: TaskStatus
    note: str | None = None
    completed_at: datetime | None = None


class FollowUpWithCase(FollowUp):
    case_id: str
    beneficiary_name: str


class Message(APIModel):
    id: str
    actor: Literal["Care worker", "Beneficiary"]
    text: str
    timestamp: datetime


class ActivityEvent(APIModel):
    id: str
    case_id: str
    actor: Actor
    type: str
    description: str
    timestamp: datetime


class RenewalCase(APIModel):
    case_id: str
    beneficiary_id: str
    beneficiary_name: str
    renewal_due_date: date
    renewal_status: RenewalStatus
    assigned_caseworker: str
    preferred_contact_method: Literal["Phone", "In-app message", "Email"]
    documentation_requirements: list[DocumentRequirement]
    document_requests: list[DocumentRequest]
    follow_ups: list[FollowUp]
    messages: list[Message]
    activity_history: list[ActivityEvent]
    workflow_stage: int = Field(ge=0, le=6)
    priority: Priority
    priority_reasons: list[str]
    household_size: int | None = Field(default=None, gt=0)
    program: str = "Medicaid renewal demo"
    jurisdiction: str = "DEMO"
    income_current: int | None = None
    income_previous: int | None = None
    household_changed: bool | None = None
    conflicting_information: bool | None = None
    risk_flags: list[str] = Field(default_factory=list)
    latest_assessment_id: str | None = None
    reference_date: date


class Distribution(APIModel):
    name: Priority
    value: int


class DashboardSummary(APIModel):
    active: int
    high: int
    due_soon: int
    missing: int
    awaiting: int
    distribution: list[Distribution]
    total_renewal_cases: int
    cases_requiring_attention: int
    due_within7_days: int = Field(alias="dueWithin7Days")
    due_within30_days: int = Field(alias="dueWithin30Days")
    cases_with_missing_documents: int
    outstanding_follow_up_tasks: int
    reference_date: date
    priority_policy_version: str


class DemoStatus(APIModel):
    demo_only: Literal[True] = True
    reference_date: date | None
    seed_version: str | None
    case_count: int
    providers: dict[str, str] = Field(default_factory=lambda: {"jev": "not_evaluated", "openai": "not_evaluated"})


class ResetInput(APIModel):
    reference_date: date | None = None


class EvaluateInput(APIModel):
    case_id: str = Field(min_length=1, max_length=100)
    reference_date: date | None = None


class DemoStateResponse(APIModel):
    version: Literal[1] = 1
    reference_date: date | None
    cases: list[RenewalCase]
