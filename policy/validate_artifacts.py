"""Offline consistency checks for Stage 1A research artifacts; no eligibility evaluation."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate():
    catalog = json.loads((ROOT / 'maryland_magi_rules.json').read_text())
    schema = json.loads((ROOT / 'synthetic_case.schema.json').read_text())
    require(catalog['stage'] == '1A', 'Stage must remain 1A')
    require(catalog['review_status'] == 'pending_user_review', 'Review gate missing')
    date.fromisoformat(catalog['researched_on'])
    sources = catalog['sources']
    for sid, source in sources.items():
        host = urlparse(source['url']).hostname
        require(host in {'regs.maryland.gov', 'health.maryland.gov',
                         'www.marylandhealthconnection.gov', 'www.ecfr.gov',
                         'www.govinfo.gov', 'www.medicaid.gov'}, f'Nonofficial source: {sid}')
        require(source['section'] and source['effective_date_note'], f'Missing provenance: {sid}')
        date.fromisoformat(source['accessed_on'])
        if source['effective_date']:
            date.fromisoformat(source['effective_date'])
    fields = catalog['input_fields']
    for path in fields:
        node = schema
        for part in path.split('.'):
            require(part in node.get('properties', {}), f'Undeclared schema input: {path}')
            node = node['properties'][part]
        require('null' in node.get('type', []), f'Unknown facts cannot be retained: {path}')
    seen = set()
    for rule in catalog['rules']:
        rid = rule['rule_id']
        require(rid not in seen, f'Duplicate rule: {rid}')
        seen.add(rid)
        require(rule['executable'] is False, f'Executable rule: {rid}')
        require(rule['review_status'] == 'pending_user_review', f'Review gate: {rid}')
        require(rule['coverage_groups'] and rule['required_input_fields'], f'Missing scope/inputs: {rid}')
        require(rule['effective_date_note'], f'Missing date qualification: {rid}')
        if rule['effective_date']:
            date.fromisoformat(rule['effective_date'])
        for ref in rule['source_refs']:
            require(ref['source_id'] in sources and ref['section'], f'Broken citation: {rid}')
        require(rule['source_refs'], f'No source: {rid}')
        require(set(rule['required_input_fields']) <= fields.keys(), f'Unknown input: {rid}')
        if rule['rule_type'] == 'future':
            require(rule['verification_status'] == 'future_not_in_initial_scope', f'Future rule not quarantined: {rid}')
    adult, fpl = catalog['threshold_tables']
    require(adult['amounts_usd'] == dict(zip(map(str, range(1, 9)),
                [1835, 2490, 3142, 3795, 4449, 5102, 5755, 6409])), 'Adult transcription changed')
    require(adult['includes_five_point_disregard'] and not adult['extrapolate'], 'Threshold safeguards missing')
    require(fpl['amounts_usd']['1'] == 15960 and fpl['additional_person_usd'] == 5680, 'FPL transcription changed')
    for n in range(1, 9):
        require(fpl['amounts_usd'][str(n)] == 15960 + (n - 1) * 5680, 'FPL interval mismatch')
    require(len({q['id'] for q in catalog['open_questions']}) == 10, 'Missing/duplicate open questions')
    forbidden = {'priority_label', 'provisional_priority', 'labeling_rationale', 'P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE'}
    def walk(value):
        if isinstance(value, dict):
            require(not (value.keys() & forbidden), 'Premature labels in artifacts')
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str):
            require(value not in forbidden, 'Premature label enum')
    walk(catalog)
    walk(schema)
    print(f'PASS: {len(seen)} research rules, {len(sources)} official sources, '
          f'{len(fields)} schema input paths, 2 threshold tables, 10 open questions.')
    print('Stage 1A rules remain non-executable and pending review; its catalog/schema contain no priority labels.')


if __name__ == '__main__':
    validate()
