from datetime import date, datetime
from typing import Literal
from pydantic import Field
from app.schemas.base import APIModel


class PolicyPage(APIModel):
    page: int = Field(ge=1)
    text: str


class CandidateProposal(APIModel):
    # Required nullable fields map cleanly to strict OpenAI structured outputs.
    name: str
    description: str
    source_page: int
    source_section: str
    source_passage: str
    effective_date: str | None
    condition_json: str | None
    resulting_flag: str
    recommended_action: str
    needs_review: bool
    review_reason: str | None


class CandidateBatch(APIModel):
    candidates: list[CandidateProposal]


class CandidateRule(APIModel):
    rule_id: str
    name: str
    description: str
    jurisdiction: str = "DEMO"
    program: str = "Medicaid renewal demo"
    effective_date: date | None
    version: int = Field(ge=1)
    source_document_id: str
    source_page: int | None = None
    source_section: str
    source_passage: str
    condition: dict | None
    resulting_flag: str
    recommended_action: str
    status: Literal["draft", "needs_review", "approved", "rejected", "superseded"]
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    needs_review_reasons: list[str] = Field(default_factory=list)
    extraction_status: str = "built_in_demo_fixture"
    extraction_model: str | None = None


class ExtractionResult(APIModel):
    status: Literal["evaluated", "not_evaluated", "deterministic_mock", "failed"]
    model_id: str | None = None
    evaluated_at: datetime
    proposals: list[CandidateProposal] = Field(default_factory=list)
    reason: str | None = None


class PolicyResponse(APIModel):
    id: str
    title: str
    fictional: Literal[True] = True
    pages: list[PolicyPage]
    candidates: list[CandidateRule]
    details: dict


class RuleHistory(APIModel):
    rule_id: str
    versions: list[CandidateRule]


class ReviewInput(APIModel):
    version: int = Field(ge=1)
    reviewer: str = Field(min_length=1,max_length=100)
    review_note: str = Field(min_length=1,max_length=2000)


class VersionInput(APIModel):
    base_version: int = Field(ge=1)
    reviewer: str = Field(min_length=1,max_length=100)
    review_note: str = Field(min_length=1,max_length=2000)
    candidate: CandidateProposal
