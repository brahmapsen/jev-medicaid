from datetime import datetime
from typing import Literal
from pydantic import Field, model_validator
from app.schemas.base import APIModel

Task = Literal["document_type", "follow_up", "evidence_sufficiency"]
DocumentLabel = Literal["Proof of income", "Proof of residency", "Identity document", "Household information", "Other", "Uncertain"]
FollowUpLabel = Literal["Contact beneficiary", "Request missing documents", "Verify conflicting information", "Escalate for specialist review", "No immediate action"]
EvidenceLabel = Literal["Sufficient for preliminary review", "Incomplete", "Unrelated", "Uncertain"]
LABELS = {
    "document_type": ["Proof of income", "Proof of residency", "Identity document", "Household information", "Other", "Uncertain"],
    "follow_up": ["Contact beneficiary", "Request missing documents", "Verify conflicting information", "Escalate for specialist review", "No immediate action"],
    "evidence_sufficiency": ["Sufficient for preliminary review", "Incomplete", "Unrelated", "Uncertain"],
}


class ClassificationResult(APIModel):
    task: Task
    status: Literal["evaluated", "not_evaluated", "deterministic_mock"]
    label: DocumentLabel | FollowUpLabel | EvidenceLabel | None = None
    confidence: float | None = Field(default=None,ge=0,le=1,allow_inf_nan=False)
    probabilities: dict[str, float] | None = None
    model_id: str | None = None
    evaluated_at: datetime
    human_review_required: bool = True
    reason: str | None = None
    document_id: str | None = None

    @model_validator(mode="after")
    def validate_label_and_probabilities(self):
        import math
        if self.label is not None and self.label not in LABELS[self.task]:
            raise ValueError("Label is not allowed for this task")
        if self.status == "not_evaluated" and (self.label is not None or self.confidence is not None or self.probabilities is not None):
            raise ValueError("Unevaluated results cannot contain predictions")
        if self.status != "not_evaluated" and self.label is None:
            raise ValueError("Evaluated results require a label")
        if self.probabilities is not None:
            if not self.probabilities or not set(self.probabilities)<=set(LABELS[self.task]):
                raise ValueError("Unexpected probability labels")
            if any(not math.isfinite(v) or not 0<=v<=1 for v in self.probabilities.values()):
                raise ValueError("Invalid probabilities")
            if not math.isclose(sum(self.probabilities.values()),1,abs_tol=0.02):
                raise ValueError("Probabilities must sum to one")
            if self.label not in self.probabilities:
                raise ValueError("Selected label is missing from probabilities")
        return self


class ClassificationInput(APIModel):
    fictional: Literal[True]
    task: Task
    text: str = Field(default="",max_length=12000)
    requested_evidence: str | None = Field(default=None,max_length=2000)
    case_id: str | None = Field(default=None,max_length=100)


class DocumentClassificationInput(APIModel):
    fictional: Literal[True]
    task: Literal["document_type", "evidence_sufficiency"] = "document_type"
    text: str | None = Field(default=None,max_length=12000)
