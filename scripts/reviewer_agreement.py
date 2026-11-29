"""Compute unweighted Cohen's kappa for two blinded reviewers, offline."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from scripts.generate_held_out_benchmark import FIELDS

LABELS = ('P1_URGENT', 'P2_PRIORITY', 'P3_ROUTINE')


def read_sheet(path, *, template=False):
    records = {}
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError(f'{path}: labeling columns changed')
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'{path}: malformed CSV row {reader.line_num}')
            cid = row['case_id']
            if not cid or cid in records:
                raise ValueError(f'{path}: blank or duplicate case ID at row {reader.line_num}')
            priority = row['reviewer_priority'].strip().upper()
            if priority and priority not in LABELS:
                raise ValueError(f'{path}: invalid reviewer priority for {cid}')
            if template and (priority or row['reviewer_notes']):
                raise ValueError(f'{path}: expected the original blank template')
            records[cid] = (row['narrative'], row['assessment_date'], priority)
    if not records:
        raise ValueError(f'{path}: no cases')
    return records


def agreement(template_path, reviewer_a_path, reviewer_b_path):
    template = read_sheet(template_path, template=True)
    a = read_sheet(reviewer_a_path)
    b = read_sheet(reviewer_b_path)
    for path, sheet in ((reviewer_a_path, a), (reviewer_b_path, b)):
        if sheet.keys() != template.keys():
            raise ValueError(f'{path}: case IDs differ from the blank template')
        if any(sheet[cid][:2] != original[:2] for cid, original in template.items()):
            raise ValueError(f'{path}: narrative or assessment date differs from the blank template')

    complete = [cid for cid in sorted(template) if a[cid][2] and b[cid][2]]
    counts = Counter((a[cid][2], b[cid][2]) for cid in complete)
    matrix = {x: {y: counts[x, y] for y in LABELS} for x in LABELS}
    disagreements = [{'case_id': cid, 'reviewer_a': a[cid][2], 'reviewer_b': b[cid][2]}
                     for cid in complete if a[cid][2] != b[cid][2]]
    n = len(complete)
    matches = n - len(disagreements)
    expected_numerator = sum(sum(matrix[x].values()) * sum(matrix[y][x] for y in LABELS) for x in LABELS)
    denominator = n * n - expected_numerator
    return dict(
        total_cases=len(template), paired_cases=n, incomplete_cases=len(template) - n,
        missing_reviewer_a=sum(not record[2] for record in a.values()),
        missing_reviewer_b=sum(not record[2] for record in b.values()),
        agreements=matches, disagreements=len(disagreements), observed_agreement=matches / n if n else None,
        expected_agreement=expected_numerator / (n * n) if n else None,
        cohens_kappa=(matches * n - expected_numerator) / denominator if denominator else None,
        kappa_undefined_reason=None if denominator else ('no_complete_pairs' if not n else 'expected_agreement_is_one'),
        confusion_matrix_a_rows_b_columns=matrix, disagreement_cases=disagreements)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path)
    parser.add_argument('reviewer_a', type=Path)
    parser.add_argument('reviewer_b', type=Path)
    args = parser.parse_args()
    try:
        result = agreement(args.template, args.reviewer_a, args.reviewer_b)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
