import csv
import json
from datetime import datetime

import pytest

from scripts.generate_held_out_benchmark import FIELDS, RELEASE, generate, inventory, verify
from scripts.reviewer_agreement import LABELS, agreement


@pytest.mark.historical_snapshot
def test_frozen_release_reproduces_byte_for_byte(tmp_path):
    verify(RELEASE)
    manifest = json.loads((RELEASE / 'manifest.json').read_text())
    generate(tmp_path, datetime.fromisoformat(manifest['created_at']))
    verify(tmp_path)
    assert inventory(tmp_path) == inventory(RELEASE)

    with (tmp_path / 'human_labeling.csv').open('a') as file:
        file.write('\n')
    with pytest.raises(ValueError, match='hashes changed'):
        verify(tmp_path)


def sheet(path, labels, *, reverse=False, edited=False):
    records = [dict(zip(FIELDS, (f'case-{i}', 'Edited' if edited else 'Synthetic narrative',
                                '2026-11-15', label, ''), strict=True))
               for i, label in enumerate(labels)]
    with path.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(reversed(records) if reverse else records)
    return path


def test_reviewer_agreement_pairs_by_id_and_excludes_blanks(tmp_path):
    template = sheet(tmp_path / 'template.csv', [''] * 5)
    a = sheet(tmp_path / 'a.csv', [LABELS[0], LABELS[0], LABELS[1], LABELS[2], ''])
    b = sheet(tmp_path / 'b.csv', [LABELS[0], LABELS[1], LABELS[1], LABELS[2], LABELS[2]], reverse=True)
    result = agreement(template, a, b)
    assert result['paired_cases'] == 4
    assert result['missing_reviewer_a'] == result['incomplete_cases'] == 1
    assert result['observed_agreement'] == 0.75
    assert result['expected_agreement'] == 5 / 16
    assert result['cohens_kappa'] == 7 / 11
    assert result['disagreements'] == 1
    assert result['confusion_matrix_a_rows_b_columns'][LABELS[0]][LABELS[1]] == 1
    assert result['disagreement_cases'][0]['case_id'] == 'case-1'


def test_reviewer_agreement_undefined_and_rejects_edited_evidence(tmp_path):
    blank = sheet(tmp_path / 'template.csv', ['', ''])
    assert agreement(blank, blank, blank)['kappa_undefined_reason'] == 'no_complete_pairs'
    a = sheet(tmp_path / 'a.csv', [LABELS[0], LABELS[0]])
    assert agreement(blank, a, a)['kappa_undefined_reason'] == 'expected_agreement_is_one'
    b = sheet(tmp_path / 'b.csv', [LABELS[0], LABELS[0]], edited=True)
    with pytest.raises(ValueError, match='narrative or assessment date'):
        agreement(blank, a, b)
