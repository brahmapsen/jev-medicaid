"""Declarative, three-valued illustrative workflow evaluation; no eligibility decisions."""
from datetime import date
from operator import eq, ne, lt, le, gt, ge
from app.schemas.rules import All, Any, Leaf, Rule, RuleResult

COMPARE = {"eq": eq, "ne": ne, "lt": lt, "lte": le, "gt": gt, "gte": ge}


def evaluate_condition(condition, facts: dict, reference_date: date):
    if isinstance(condition, (All, Any)):
        results = [evaluate_condition(c, facts, reference_date) for c in (condition.all if isinstance(condition, All) else condition.any)]
        states = [r[0] for r in results]
        state = (False if False in states else None if None in states else True) if isinstance(condition, All) else (True if True in states else None if None in states else False)
        return state, {k: v for r in results for k, v in r[1].items()}, sorted({k for r in results for k in r[2]})
    value = facts.get(condition.fact)
    relevant = {condition.fact: value}
    if condition.operator == "missing":
        return value is None, relevant, []
    if value is None:
        return None, relevant, [condition.fact]
    try:
        if condition.fact == "renewalDueDate":
            value = date.fromisoformat(value) if isinstance(value, str) else value
            if not isinstance(value, date):
                raise TypeError("Expected date")
        elif condition.fact in {"missingDocumentCount", "pendingFollowUpCount"}:
            if type(value) not in {int, float}:
                raise TypeError("Expected numeric fact")
        elif type(value) is not bool:
            raise TypeError("Expected boolean fact")
        if condition.operator == "days_until":
            return COMPARE[condition.comparison]((value - reference_date).days, condition.value), relevant, []
        operand = condition.value
        if condition.fact == "renewalDueDate":
            operand = [date.fromisoformat(v) for v in operand] if isinstance(operand, list) else date.fromisoformat(operand)
        state = value in operand if condition.operator == "in" else COMPARE[condition.operator](value, operand)
        return state, relevant, []
    except (ValueError, TypeError):
        return None, relevant, [condition.fact]


def evaluate_rules(rules: list[Rule], facts: dict, reference_date: date, jurisdiction: str, program: str) -> list[RuleResult]:
    results = []
    for rule in sorted(rules, key=lambda r: (r.rule_id, r.version)):
        if rule.status != "approved" or rule.effective_date > reference_date or rule.jurisdiction != jurisdiction or rule.program != program:
            continue
        state, relevant, missing = evaluate_condition(rule.condition, facts, reference_date)
        status = "insufficient_data" if state is None else "matched" if state else "not_matched"
        results.append(RuleResult(rule_name=rule.name,rule_id=rule.rule_id, version=rule.version, status=status,
            relevant_facts=relevant, missing_facts=missing,
            resulting_flag=rule.resulting_flag if state is True else None,
            recommended_action=rule.recommended_action if state is True else None,
            explanation=f"{rule.name}: {status}; facts={relevant}. Illustrative workflow rule only.",
            source_document_id=rule.source_document_id, source_page=rule.source_page,
            source_section=rule.source_section, source_passage=rule.source_passage))
    return results
