from datetime import datetime

import pytest

from scripts.generate_stage1e_benchmark import FIELDS, RELEASE, generate, inventory, read_json, verify, write_csv, write_jsonl
from scripts.stage1e_agreement import agreement, compare


@pytest.mark.historical_snapshot
def test_frozen_release_reproduces_byte_for_byte(tmp_path):
    manifest = read_json(RELEASE / 'manifest.json')
    generate(tmp_path, datetime.fromisoformat(manifest['created_at']))
    assert inventory(tmp_path) == inventory(RELEASE)
    report = verify(tmp_path)
    assert report['duplicate_audit']['normalized_narrative_trigrams']['pairs_compared'] == 168000
    assert report['provider_payload_pairs_checked'] == 600


def test_agreement_keeps_references_and_adjudication_distinct(tmp_path):
    template = [
        dict(case_id=f'case-{i}', narrative=f'Evidence {i}', assessment_date='2026-11-15',
             reviewer_label='', reviewer_rationale='', uncertainty_flag='')
        for i in range(5)
    ]
    p1, p2, p3 = ('P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE')

    def sheet(name, labels, uncertainty=None, reverse=False):
        path = tmp_path / name
        items = [dict(row, reviewer_label=label,
                      uncertainty_flag='yes' if i == uncertainty else '') for i, (row, label) in
                 enumerate(zip(template, labels, strict=True))]
        write_csv(path, FIELDS, reversed(items) if reverse else items)
        return path

    blank = sheet('blank.csv', [''] * 5)
    reviewer_a = sheet('reviewer-a.csv', [p1, p2, p2, p3, ''], uncertainty=0)
    reviewer_b = sheet('reviewer-b.csv', [p1, p1, p2, p3, p3], reverse=True)
    annotations = tmp_path / 'annotations.jsonl'
    write_jsonl(annotations, [
        dict(case_id=row['case_id'], provisional_priority=label)
        for row, label in zip(template, (p1, p2, p1, p3, p3), strict=True)
    ])
    single = agreement(blank, annotations, [reviewer_a])
    assert single['human_human_agreement'] is None
    report = agreement(blank, annotations, [reviewer_a, reviewer_b])
    human = report['human_human_agreement']
    assert human['observed_agreement'] == .75
    assert human['cohens_kappa'] == 7 / 11
    assert human['confusion_matrix'][p2][p1] == 1
    assert human['disagreements_by_row_class'][p2] == 1
    assert human['disagreements_by_column_class'][p1] == 1
    assert report['human_generated_label_agreement']['reviewer_a']['rows'] == 'generated_provisional'
    assert {r['case_id'] for r in report['adjudication_cases']} == {'case-0', 'case-1', 'case-2', 'case-4'}


def test_kappa_undefined_for_empty_or_constant_pairs():
    assert compare({'x': ''}, {'x': 'P1_URGENT'}, 'a', 'b')['kappa_undefined_reason'] == 'no_complete_pairs'
    assert compare({'x': 'P1_URGENT'}, {'x': 'P1_URGENT'}, 'a', 'b')[
        'kappa_undefined_reason'] == 'expected_agreement_is_one'
