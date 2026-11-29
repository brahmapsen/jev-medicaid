"""Offline Stage 1B artifact checks, not model evaluation or eligibility validation."""
import json
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    data = json.loads((ROOT / 'priority_examples.json').read_text())
    catalog = json.loads((ROOT / 'maryland_magi_rules.json').read_text())
    rubric = (ROOT.parent / 'rubric.md').read_text()
    rules = {r['rule_id'] for r in catalog['rules']}
    questions = {q['id'] for q in catalog['open_questions']}
    criteria = {'P1_URGENT': {'U1', 'U2', 'U3'},
                'P2_PRIORITY': {'T1', 'T2', 'T3', 'T4'},
                'P3_ROUTINE': {'R1'}}
    reviews = {'H01_POLICY', 'H02_FACT_CONFLICT', 'H03_CLOCK', 'H04_PATHWAY',
               'H05_ACCESS', 'H06_ACCOMMODATION', 'H07_LABEL_AMBIGUITY'}
    require(data['stage'] == '1B' and data['review_status'] == 'pending_user_approval', 'Review gate')
    require(data['policy_catalog_version'] == catalog['catalog_version'], 'Catalog version')
    require(len(data['examples']) == 15, 'Exactly 15 examples required')
    ids = set()
    counts = Counter()
    review_count = 0
    for item in data['examples']:
        ident = item['case_id']
        require(ident not in ids and ident in rubric, f'Duplicate/missing ID: {ident}')
        ids.add(ident)
        require(item['synthetic'] is True, f'Synthetic flag: {ident}')
        require(item['as_of_date'] == data['observation_date'], f'Observation date: {ident}')
        observed = date.fromisoformat(item['as_of_date'])
        a = item['annotations']
        priority = a['provisional_priority']
        counts[priority] += 1
        require(priority in criteria, f'Unknown priority: {ident}')
        require(a['criterion_ids'] and set(a['criterion_ids']) <= criteria[priority], f'Criteria mismatch: {ident}')
        require(a['human_review_required'] == bool(a['human_review_reasons']), f'Review mismatch: {ident}')
        require(set(a['human_review_reasons']) <= reviews, f'Unknown review code: {ident}')
        review_count += a['human_review_required']
        require(a['policy_rule_refs'] and set(a['policy_rule_refs']) <= rules, f'Broken policy ref: {ident}')
        require(set(a['policy_open_question_refs']) <= questions, f'Broken question ref: {ident}')
        require(a['status'] == 'proposed_pending_user_approval' and not a['independently_validated'], f'Validation claim: {ident}')
        require(a['rationale'] and a['rubric_version'] == '0.1.0', f'Annotation missing: {ident}')
        narrative = item['narrative']
        require(len(narrative) > 40, f'Missing vignette: {ident}')
        for token in {*criteria, *rules, *reviews, *questions, 'R1', 'U1', 'U2', 'U3', 'T1', 'T2', 'T3', 'T4', 'provisional_priority', 'rationale'}:
            require(token not in narrative, f'Annotation leakage {token}: {ident}')
        if a['active_deadline']:
            days = (date.fromisoformat(a['active_deadline']) - observed).days
            if 'U1' in a['criterion_ids']:
                require(days <= 7, f'U1 deadline band: {ident}')
            if 'T1' in a['criterion_ids']:
                require(8 <= days <= 30, f'T1 deadline band: {ident}')
    require(ids == {f'MD-EX-{i:03d}' for i in range(1, 16)}, 'Example ID sequence')
    print('PASS: 15 examples; IDs, policy references, review codes, date bands and narrative/annotation separation.')
    print(f'Proposed labels: {dict(sorted(counts.items()))}; special review flags: {review_count}.')
    print('Stage 1B example consistency only; these labels are not independently validated.')


if __name__ == '__main__':
    main()
