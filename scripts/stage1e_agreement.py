"""Calculate independent human and generator agreement for Stage 1E offline."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from benchmark.stage1d.scenarios import PRIORITIES
from scripts.generate_stage1e_benchmark import FIELDS
from scripts.validate_maryland_dataset import rows


def read_sheet(path, *, blank=False):
    records = {}
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f'{path}: worksheet columns changed')
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'{path}: malformed row {reader.line_num}')
            cid = row['case_id']
            label = row['reviewer_label'].strip().upper()
            uncertainty = row['uncertainty_flag'].strip().lower()
            rationale = row['reviewer_rationale'].strip()
            if not cid or cid in records or label not in ('', *PRIORITIES) or uncertainty not in ('', 'yes', 'no'):
                raise ValueError(f'{path}: invalid ID, label, or uncertainty flag on row {reader.line_num}')
            if blank and (label or uncertainty or rationale):
                raise ValueError(f'{path}: expected the original blank reviewer worksheet')
            records[cid] = dict(evidence=(row['narrative'], row['assessment_date']),
                                label=label, uncertain=uncertainty == 'yes', rationale=rationale)
    if not records:
        raise ValueError(f'{path}: empty worksheet')
    return records


def compare(left, right, left_name, right_name):
    complete = [cid for cid in sorted(left) if left[cid] and right[cid]]
    counts = Counter((left[cid], right[cid]) for cid in complete)
    matrix = {a: {b: counts[a, b] for b in PRIORITIES} for a in PRIORITIES}
    disagreements = [cid for cid in complete if left[cid] != right[cid]]
    n = len(complete)
    matches = n - len(disagreements)
    expected_numerator = sum(sum(matrix[a].values()) * sum(matrix[b][a] for b in PRIORITIES)
                             for a in PRIORITIES)
    denominator = n * n - expected_numerator
    return dict(rows=left_name, columns=right_name,
                total_cases=len(left), paired_cases=n, agreements=matches, disagreements=len(disagreements),
                missing={left_name: sum(not label for label in left.values()),
                         right_name: sum(not label for label in right.values())},
                observed_agreement=matches / n if n else None,
                expected_agreement=expected_numerator / (n * n) if n else None,
                cohens_kappa=(matches * n - expected_numerator) / denominator if denominator else None,
                kappa_undefined_reason=None if denominator else ('no_complete_pairs' if not n else 'expected_agreement_is_one'),
                confusion_matrix=matrix,
                disagreements_by_row_class={label: sum(left[cid] == label for cid in disagreements) for label in PRIORITIES},
                disagreements_by_column_class={label: sum(right[cid] == label for cid in disagreements) for label in PRIORITIES},
                disagreement_cases=[dict(case_id=cid, row_label=left[cid], column_label=right[cid]) for cid in disagreements])


def agreement(template_path, annotations_path, review_paths):
    if len(review_paths) not in {1, 2}:
        raise ValueError('Provide one or two reviewer worksheets')
    if len({path.resolve() for path in review_paths}) != len(review_paths):
        raise ValueError('Use a separate worksheet for each independent reviewer')
    template = read_sheet(template_path, blank=True)
    refs = rows(annotations_path)
    generated = {a['case_id']: a['provisional_priority'] for a in refs}
    if len(generated) != len(refs) or not template.keys() <= generated.keys() or set(generated.values()) - set(PRIORITIES):
        raise ValueError('Invalid, duplicate or missing provisional annotations')
    generated = {cid: generated[cid] for cid in template}
    reviewers = {}
    for name, path in zip(('reviewer_a', 'reviewer_b'), review_paths):
        sheet = read_sheet(path)
        if sheet.keys() != template.keys() or any(sheet[cid]['evidence'] != template[cid]['evidence'] for cid in template):
            raise ValueError(f'{path}: worksheet IDs or evidence changed')
        reviewers[name] = sheet
    human_labels = {name: {cid: row['label'] for cid, row in sheet.items()} for name, sheet in reviewers.items()}
    human_generated = {name: compare(generated, labels, 'generated_provisional', name)
                       for name, labels in human_labels.items()}
    human_human = (compare(human_labels['reviewer_a'], human_labels['reviewer_b'], 'reviewer_a', 'reviewer_b')
                   if len(reviewers) == 2 else None)
    adjudication = []
    for cid in sorted(template):
        reasons = []
        labels = {name: sheet[cid]['label'] for name, sheet in reviewers.items()}
        for name, sheet in reviewers.items():
            if not labels[name]:
                reasons.append(f'{name}_missing_label')
            elif labels[name] != generated[cid]:
                reasons.append(f'{name}_differs_from_generated_provisional')
            if sheet[cid]['uncertain']:
                reasons.append(f'{name}_uncertain')
        if len(labels) == 2 and all(labels.values()) and len(set(labels.values())) == 2:
            reasons.append('human_reviewers_disagree')
        if reasons:
            adjudication.append(dict(case_id=cid, generated_provisional=generated[cid], reviewer_labels=labels,
                                     reasons=reasons))
    return dict(human_generated_label_agreement=human_generated, human_human_agreement=human_human,
                adjudication_cases=adjudication, adjudication_case_count=len(adjudication))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path)
    parser.add_argument('annotations', type=Path)
    parser.add_argument('reviewer_a', type=Path)
    parser.add_argument('reviewer_b', type=Path, nargs='?')
    args = parser.parse_args()
    try:
        result = agreement(args.template, args.annotations,
                           [p for p in (args.reviewer_a, args.reviewer_b) if p is not None])
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
