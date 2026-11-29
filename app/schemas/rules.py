from datetime import date, datetime
import math
from typing import Literal
from pydantic import Field, model_validator
from app.schemas.base import APIModel

Fact = Literal["renewalDueDate", "missingDocumentCount", "incomeChanged", "householdChanged", "conflictingInformation", "noOutreachResponse", "renewalComplete", "pendingFollowUpCount"]
Operator = Literal["eq", "ne", "lt", "lte", "gt", "gte", "in", "missing", "days_until"]


class Leaf(APIModel):
    fact: Fact
    operator: Operator
    value: bool | int | float | str | list[bool | int | float | str] | None = None
    comparison: Literal["eq", "ne", "lt", "lte", "gt", "gte"] | None = None

    @model_validator(mode="after")
    def validate_operand(self):
        numeric_facts = {"missingDocumentCount", "pendingFollowUpCount"}
        boolean_facts = {"incomeChanged", "householdChanged", "conflictingInformation", "noOutreachResponse", "renewalComplete"}
        if self.operator == "missing":
            if self.value is not None or self.comparison is not None:
                raise ValueError("missing has no operand or comparison")
            return self
        if self.operator == "days_until":
            if self.fact != "renewalDueDate" or type(self.value) is not int or not self.comparison:
                raise ValueError("days_until requires renewalDueDate, integer threshold and comparison")
            return self
        if self.comparison is not None:
            raise ValueError("comparison is only valid for days_until")
        values = self.value if self.operator == "in" else [self.value]
        if self.operator == "in" and (not isinstance(values, list) or not values):
            raise ValueError("in requires a nonempty list")
        for value in values:
            if type(value) is float and not math.isfinite(value):
                raise ValueError("Finite numeric operands required")
            if self.fact in numeric_facts and type(value) not in (int, float):
                raise ValueError("numeric operand required")
            if self.fact in boolean_facts and (type(value) is not bool or self.operator not in {"eq", "ne", "in"}):
                raise ValueError("boolean facts require eq/ne/in and boolean operands")
            if self.fact == "renewalDueDate":
                if not isinstance(value, str):
                    raise ValueError("date operand required")
                date.fromisoformat(value)
        return self


class All(APIModel):
    all: list["Condition"] = Field(min_length=1, max_length=20)


class Any(APIModel):
    any: list["Condition"] = Field(min_length=1, max_length=20)


Condition = Leaf | All | Any
All.model_rebuild()
Any.model_rebuild()


class Rule(APIModel):
    rule_id: str
    name: str
    description: str
    jurisdiction: str = "DEMO"
    program: str = "Medicaid renewal demo"
    effective_date: date
    version: int = Field(ge=1)
    source_document_id: str
    source_page: int | None = Field(default=None, ge=1)
    source_section: str
    source_passage: str
    condition: Condition
    resulting_flag: str
    recommended_action: str
    status: Literal["draft", "needs_review", "approved", "rejected", "superseded"]
    reviewer: str | None = None
    reviewed_at: datetime | None = None

    @model_validator(mode="after")
    def bounded_tree(self):
        def depth(node):
            children = node.all if isinstance(node, All) else node.any if isinstance(node, Any) else []
            return 1 + max((depth(c) for c in children), default=0)
        if depth(self.condition) > 8:
            raise ValueError("Condition depth exceeds eight levels")
        return self


class RuleResult(APIModel):
    rule_name: str | None = None
    rule_id: str
    version: int
    status: Literal["matched", "not_matched", "insufficient_data"]
    relevant_facts: dict
    missing_facts: list[str]
    resulting_flag: str | None
    recommended_action: str | None
    explanation: str
    source_document_id: str
    source_page: int | None
    source_section: str
    source_passage: str


class AssessmentResult(APIModel):
    id: str | None = None
    case_id: str
    reference_date: date
    evaluated_at: datetime
    input_facts: dict
    rule_results: list[RuleResult]
    missing_evidence: list[str]
    conflicting_evidence: list[str]
    risk_flags: list[str]
    priority: Literal["High", "Medium", "Low"]
    priority_reasons: list[str]
    priority_policy_version: str = "workflow-priority-v1"
    recommended_actions: list[str]
    classifications: list[dict] = Field(default_factory=lambda: [{"status": "not_evaluated", "reason": "Deterministic preview only; classification runs in the case-assessment workflow"}])
    workflow_trace: list[str]
    explanation: str
    explanation_source: Literal["deterministic", "openai_grounded_template"] = "deterministic"
    operational_recommendations: list[dict] = Field(default_factory=list)
    explanation_generation: dict = Field(default_factory=lambda: {"status":"not_evaluated"})
    intermediate_results: dict = Field(default_factory=dict)
    workflow_version: str = "deterministic-stage2"
