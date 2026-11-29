"""Local Streamlit viewer for the held-out benchmark."""
import argparse
import csv
import json
import re
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile

import streamlit as st

from scripts.reviewer_agreement import FIELDS as LEGACY_FIELDS, LABELS
from scripts.stage1e_agreement import FIELDS as STAGE1E_FIELDS
from scripts.validate_maryland_dataset import rows as read_jsonl

ROOT = Path(__file__).resolve().parents[1]
REVIEW_ROOT = ROOT / 'review_work'


@dataclass(frozen=True)
class ReviewRelease:
    directory: str
    title: str
    fields: tuple
    priority: str
    rationale: str
    uncertainty: bool = False

    @property
    def path(self):
        return ROOT / 'benchmark' / self.directory


STAGE1E = ReviewRelease('stage1e/v1.0.0', 'Stage 1E · v1.0.0', STAGE1E_FIELDS,
                         'reviewer_label', 'reviewer_rationale', uncertainty=True)
LEGACY = ReviewRelease('held_out/v1.0.0', 'Earlier holdout · v1.0.0', tuple(LEGACY_FIELDS),
                       'reviewer_priority', 'reviewer_notes')

BLANK = ''
DISPLAY = {
    BLANK: 'Leave priority blank',
    'P1_URGENT': 'P1 · Urgent',
    'P2_PRIORITY': 'P2 · Priority',
    'P3_ROUTINE': 'P3 · Routine',
}


def read_review(path, release):
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != release.fields:
            raise ValueError(f'{path.name} has unexpected columns.')
        records = {}
        for row in reader:
            cid = row['case_id']
            if (not cid or cid in records or None in row or any(value is None for value in row.values())
                    or row[release.priority] not in (BLANK, *LABELS)
                    or row.get('uncertainty_flag', BLANK) not in (BLANK, 'yes', 'no')):
                raise ValueError(f'{path.name} has a malformed row for {cid}.')
            records[cid] = row
    if not records:
        raise ValueError(f'{path.name} has no cases.')
    return records


def load_review(template, path, release):
    if not path.exists():
        return [dict(row) for row in template.values()]

    saved = read_review(path, release)
    if saved.keys() != template.keys() or any(
        any(saved[cid][key] != original[key] for key in ('narrative', 'assessment_date'))
        for cid, original in template.items()
    ):
        raise ValueError('The saved worksheet does not match the benchmark case IDs and evidence.')
    return [saved[cid] for cid in template]


def csv_text(rows, fields):
    buffer = StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def save_review(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(csv_text(rows, fields))
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def change_case(key, cid):
    st.session_state[key] = cid


def case_picker(case_ids, key, label):
    positions = {cid: index for index, cid in enumerate(case_ids)}
    selected = st.selectbox(label, case_ids, key=key,
                            format_func=lambda cid: f'{positions[cid] + 1} of {len(case_ids)} · {cid}')
    position = positions[selected]
    previous, following = st.columns(2)
    previous.button('Previous case', key=f'{key}_previous', disabled=position == 0,
                    on_click=change_case, args=(key, case_ids[max(0, position - 1)]))
    following.button('Next case', key=f'{key}_next', disabled=position == len(case_ids) - 1,
                     on_click=change_case, args=(key, case_ids[min(position + 1, len(case_ids) - 1)]))
    return selected, position


def show_narrative(narrative):
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', narrative)
    for start in range(0, len(sentences), 3):
        st.markdown(' '.join(sentences[start:start + 3]).replace('$', r'\$'))


def load_examples(review_ids, release):
    narratives = [row for row in read_jsonl(release.path / 'narratives.jsonl') if row['case_id'] not in review_ids]
    annotations = {row['case_id']: row for row in read_jsonl(release.path / 'annotations.jsonl')
                   if row['case_id'] not in review_ids}
    if len(narratives) != 210 or len(annotations) != 210 or {r['case_id'] for r in narratives} != annotations.keys():
        raise ValueError('Expected 210 labeled cases outside the review worksheet.')
    default_date = None
    if any('assessment_date' not in row for row in narratives):
        default_date = json.loads((release.path / 'manifest.json').read_text(encoding='utf-8'))['assessment_date']
    return {row['case_id']: {'assessment_date': default_date} | row | annotations[row['case_id']]
            for row in narratives}


def show_examples(review_ids, release):
    try:
        examples = load_examples(review_ids, release)
    except (OSError, KeyError, ValueError) as exc:
        st.error(f'Could not open the labeled cases. {exc}')
        return

    st.caption('The synthetic-data generator assigned these provisional labels. '
               'Finish any independent review first because the two sets share scenario templates.')
    priority = st.selectbox('Filter by generated priority', [None, *LABELS],
                            format_func=lambda label: DISPLAY[label] if label else 'All priorities',
                            on_change=lambda: st.session_state.pop('example_picker', None))
    case_ids = [cid for cid, row in examples.items() if priority is None or row['provisional_priority'] == priority]
    selected, _ = case_picker(case_ids, 'example_picker', 'Go to labeled case')
    row = examples[selected]
    st.subheader(selected)
    st.caption(f'Assessment date {row["assessment_date"]}')
    st.info(f'Generated priority · {DISPLAY[row["provisional_priority"]]}')
    show_narrative(row['narrative'])
    st.markdown('**Why the generator assigned this label**')
    st.write(row['rationale'])
    st.caption('Matched rubric criteria · ' + ', '.join(row['criterion_ids']))


def show_review(reviewer, template, release):
    path = REVIEW_ROOT / release.directory / f'reviewer-{reviewer}.csv'
    try:
        rows = load_review(template, path, release)
        instructions = (release.path / 'reviewer_instructions.md').read_text(encoding='utf-8')
    except (OSError, ValueError) as exc:
        st.error(f'Could not open the review worksheet. {exc}')
        return

    by_id = {row['case_id']: row for row in rows}
    case_ids = list(by_id)
    def reviewed(row):
        if not release.uncertainty:
            return bool(row[release.priority] or row[release.rationale])
        return bool(row[release.rationale] and
                    (row.get('uncertainty_flag') == 'yes' or
                     (row[release.priority] and row.get('uncertainty_flag') == 'no')))

    labeled = sum(bool(row[release.priority]) and reviewed(row) for row in rows)
    notes_only = sum(not row[release.priority] and reviewed(row) for row in rows)
    remaining = len(rows) - labeled - notes_only
    st.progress((labeled + notes_only) / len(rows), text=(
        f'{labeled} labeled · {notes_only} notes only · {remaining} remaining'
    ))

    with st.sidebar:
        st.header('Review guide')
        st.markdown(instructions.split('\n', 1)[1].strip())
        st.download_button('Download saved review CSV', data=csv_text(rows, release.fields), file_name=path.name, mime='text/csv')

    if 'case_picker' not in st.session_state:
        first_remaining = next(
            (row['case_id'] for row in rows if not reviewed(row)),
            case_ids[0],
        )
        change_case('case_picker', first_remaining)
    if next_case := st.session_state.pop('next_case', None):
        change_case('case_picker', next_case)
    if notice := st.session_state.pop('save_notice', None):
        st.success(notice)

    selected, position = case_picker(case_ids, 'case_picker', 'Go to case')
    row = by_id[selected]
    st.subheader(row['case_id'])
    st.caption(f'Assessment date {row["assessment_date"]}')
    show_narrative(row['narrative'])

    priorities = (BLANK, *LABELS)
    with st.form(key=f'label_{selected}'):
        priority = st.radio('Reviewer priority', priorities, index=priorities.index(row[release.priority]),
                            format_func=DISPLAY.__getitem__)
        notes = st.text_area('Reviewer rationale' if release.uncertainty else 'Reviewer notes',
                             value=row[release.rationale],
                             placeholder='Record supporting facts or explain why the case could not be labeled.')
        if release.uncertainty:
            flags = (BLANK, 'no', 'yes')
            uncertainty = st.radio('Uncertain about this label?', flags,
                                   index=flags.index(row['uncertainty_flag']), horizontal=True,
                                   format_func=lambda flag: flag.capitalize() if flag else 'Choose yes or no')
        st.caption('Use a save button before leaving this case to keep your edits.')
        left, right = st.columns(2)
        save = left.form_submit_button('Save')
        advance = right.form_submit_button('Save and next', type='primary', disabled=position == len(rows) - 1)

    if save or advance:
        edits = {release.priority: priority, release.rationale: notes.strip()}
        if release.uncertainty:
            if not notes.strip() or not uncertainty or (not priority and uncertainty != 'yes'):
                st.error('Enter a rationale and select Yes or No. For a blank priority, select Yes.')
                return
            edits['uncertainty_flag'] = uncertainty
        try:
            saved = load_review(template, path, release)
            saved[position].update(edits)
            save_review(path, saved, release.fields)
        except (OSError, ValueError) as exc:
            st.error(f'Could not save the review. {exc}')
            return
        st.session_state.save_notice = f'Saved {selected}.'
        if advance:
            st.session_state.next_case = case_ids[position + 1]
        st.rerun()


BENCHMARK_FILTERS = {
    'All cases': lambda ref, j, l: True,
    'P1 reference': lambda ref, j, l: ref == 'P1_URGENT',
    'Either model missed P1': lambda ref, j, l: ref == 'P1_URGENT' and (j != ref or l != ref),
    'Either model predicted false P1': lambda ref, j, l: ref != 'P1_URGENT' and 'P1_URGENT' in (j, l),
    'Jev P2 → P3': lambda ref, j, l: (ref, j) == ('P2_PRIORITY', 'P3_ROUTINE'),
    'GPT-4o-mini P2 → P3': lambda ref, j, l: (ref, l) == ('P2_PRIORITY', 'P3_ROUTINE'),
    'Either model disagrees with reference': lambda ref, j, l: j != ref or l != ref,
}


def load_benchmark(stage):
    directory = ROOT / 'benchmark' / stage / 'v1.0.0'
    if stage == 'stage3b':
        narratives = read_jsonl(STAGE1E.path / 'narratives.jsonl')
        annotations = read_jsonl(STAGE1E.path / 'annotations.jsonl')
        references = {a['case_id']: dict(priority=a['provisional_priority'],
                      criterion_ids=a['criterion_ids'], rationale=a['rationale']) for a in annotations}
    else:
        narratives = read_jsonl(directory / 'validation_cases.jsonl')
        references = {a['case_id']: dict(priority=a['reference_priority'],
                      criterion_ids=a['criterion_ids'], rationale=a['reference_rationale']) for a in narratives}
    providers = {}
    for name in ('jev', 'llm'):
        results = read_jsonl(directory / f'raw_{name}.jsonl')
        providers[name] = {r['case_id']: r for r in results}
        if len(providers[name]) != len(results) or providers[name].keys() != references.keys():
            raise ValueError(f'{name} checkpoint IDs differ from the reference cases.')
    expected = 300 if stage == 'stage3b' else 200
    if len(narratives) != expected or len(references) != expected or {
        row['case_id'] for row in narratives
    } != references.keys():
        raise ValueError(f'Expected {expected} joined cases.')
    return {
        n['case_id']: dict(narrative=n['narrative'], assessment_date=n['assessment_date'],
                           reference=references[n['case_id']],
                           jev=providers['jev'][n['case_id']], llm=providers['llm'][n['case_id']])
        for n in narratives
    }


def show_benchmark(stage):
    try:
        cases = load_benchmark(stage)
    except (OSError, KeyError, ValueError) as exc:
        st.error(f'Could not open the benchmark results. {exc}')
        return

    if stage == 'stage3b':
        st.warning('This tab reveals the generated references and model results for the 90 blinded Stage 1E cases. '
                   'Finish independent labeling before browsing here.')
    st.caption('Read-only results. References are generated from synthetic facts. Filters use raw model choices.')
    picker = f'{stage}_case'
    mode = st.selectbox('Filter cases', tuple(BENCHMARK_FILTERS), key=f'{stage}_filter',
                        on_change=lambda: st.session_state.pop(picker, None))
    matches = BENCHMARK_FILTERS[mode]
    ids = [cid for cid, row in cases.items()
           if matches(row['reference']['priority'], row['jev'].get('predicted_priority'),
                      row['llm'].get('predicted_priority'))]
    st.caption(f'{len(ids)} of {len(cases)} cases')
    if not ids:
        st.info('No cases match this filter.')
        return
    cid, _ = case_picker(ids, picker, 'Go to benchmark case')
    row = cases[cid]
    st.subheader(cid)
    st.caption(f'Assessment date {row["assessment_date"]}')
    show_narrative(row['narrative'])
    ref = row['reference']
    st.info(f'Provisional reference · {DISPLAY[ref["priority"]]}')
    st.write(ref['rationale'])
    st.caption('Reference criteria · ' + ', '.join(ref['criterion_ids']))
    for column, key, title in zip(st.columns(2), ('jev', 'llm'), ('Jev', 'GPT-4o-mini'), strict=True):
        result = row[key]
        with column:
            st.markdown(f'**{title}**')
            st.write(f'Raw · {DISPLAY.get(result.get("predicted_priority"), "No prediction")}')
            st.write(f'Final · {DISPLAY.get(result.get("final_priority"), "No recommendation")}')
            if result.get('criterion'):
                st.caption(f'Model criterion · {result["criterion"]}')
            if result.get('rationale'):
                st.write(result['rationale'])
            if result['human_review_required']:
                st.caption('Human review · ' + ', '.join(reason.replace('_', ' ') for reason in result['review_reasons']))
            else:
                st.caption('Accepted without human review')


def render(reviewer, *, blinded=False, release=STAGE1E):
    st.set_page_config(page_title='CoverageSignal case review', layout='centered')
    st.title('CoverageSignal case review')
    if release == STAGE1E and not blinded:
        stages = ('stage3b', 'stage3c')
        tabs = st.tabs(['Stage 3B · 300', 'Stage 3C · 200'])
        for stage, tab in zip(stages, tabs, strict=True):
            with tab:
                show_benchmark(stage)
        return

    st.caption(f'{release.title} · Reviewer {reviewer.upper()}')
    try:
        template = read_review(release.path / 'human_labeling.csv', release)
        if any(row[field] for row in template.values() for field in release.fields[3:]):
            raise ValueError('Expected a blank labeling worksheet.')
    except (OSError, ValueError) as exc:
        st.error(f'Could not open the review worksheet. {exc}')
        return

    if blinded:
        show_review(reviewer, template, release)
        return

    review, labeled = st.tabs(['Human review · 90', 'Labeled cases · 210'])
    with review:
        show_review(reviewer, template, release)
    with labeled:
        show_examples(template.keys(), release)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewer', choices=('a', 'b'), default='a')
    parser.add_argument('--blinded', action='store_true', help='Show only the human review worksheet.')
    parser.add_argument('--dataset', choices=('stage1e', 'legacy'), default='stage1e')
    args = parser.parse_args()
    render(args.reviewer, blinded=args.blinded, release=STAGE1E if args.dataset == 'stage1e' else LEGACY)
