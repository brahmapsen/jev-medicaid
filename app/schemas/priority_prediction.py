"""Standalone benchmark contracts; existing API response contracts are unchanged."""
from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Priority = Literal['P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE']
Probability = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class NarrativeInput(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    narrative: str = Field(min_length=1, max_length=20000)
    assessment_date: date

    @field_validator('narrative')
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError('Narrative must not be blank')
        return value


class PriorityPrediction(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    schema_version: str = '1.0.0'
    status: Literal['predicted', 'abstained', 'error']
    predicted_priority: Priority | None = None
    accepted_priority: Priority | None = None
    probabilities: dict[Priority, Probability] | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    abstained: bool = True
    confidence_threshold: float = Field(ge=0, le=1)
    threshold_validated: bool = False
    human_review_required: bool = True
    human_review_reasons: list[str] = Field(default_factory=list)
    review_prediction: Literal['review_required', 'no_special_review'] | None = None
    review_confidence: float | None = Field(default=None, ge=0, le=1)
    review_probabilities: dict[Literal['review_required', 'no_special_review'], Probability] | None = None
    latency_ms: float = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    api_cost_usd: float | None = Field(default=None, ge=0)
    estimated_cost_usd: float | None = Field(default=None, ge=0)
    cost_basis: str = 'API does not report billed cost; no price configured.'
    requested_model: str
    returned_model: str | None = None
    sdk_version: str
    rubric_sha256: str
    instructions_sha256: str
    assessment_date: date
    narrative_sha256: str
    evaluated_at: datetime
    error_code: str | None = None
    http_status: int | None = None

    @model_validator(mode='after')
    def routing_consistency(self):
        if self.accepted_priority is not None and (self.human_review_required or self.abstained or self.accepted_priority != self.predicted_priority):
            raise ValueError('Accepted route cannot bypass review/abstention')
        if self.status == 'error':
            if self.predicted_priority is not None or not self.abstained or not self.human_review_required or not self.error_code:
                raise ValueError('Invalid error route')
        else:
            if self.predicted_priority is None or self.confidence is None or self.probabilities is None:
                raise ValueError('Successful prediction needs a choice, confidence and distribution')
            if self.abstained != (self.status == 'abstained'):
                raise ValueError('Inconsistent abstention status')
        return self
