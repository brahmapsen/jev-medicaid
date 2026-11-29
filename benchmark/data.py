"""Frozen, group-stratified evaluation preparation with an explicit contamination audit."""
import hashlib
import itertools
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from app.services.priority_classifier import ROOT, LABELS
from scripts.run_priority_batch import load_narratives
from scripts.validate_maryland_dataset import validate

DATA=ROOT/'datasets/maryland_magi_adults/v0.1.0'
TEMPLATE_BRANCHES = [
    ['renewal_proof','renewal_review'],['household_change','separate_return_spouse'],
    ['housing_barrier','language_barrier'],
    ['electronic_match','ex_parte_question','income_components','zero_income']]


def sha_file(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_jsonl(p):return [json.loads(s) for s in Path(p).read_text().splitlines() if s.strip()]


def load_dataset():
    validate(DATA)
    narratives={r.case_id:r.narrative for r in load_narratives(DATA/'narratives.jsonl')}
    annotations=read_jsonl(DATA/'annotations.jsonl')
    if len(annotations)!=200 or len({r['case_id'] for r in annotations})!=200:
        raise ValueError('Duplicate/missing annotation IDs')
    refs={a['case_id']:a for a in annotations}
    if narratives.keys()!=refs.keys() or any(a['provisional_priority'] not in LABELS for a in annotations):
        raise ValueError('Missing narrative/reference label')
    return narratives,refs


def shingles(text,masked=False):
    t=text.lower()
    if masked:t=re.sub(r'\$[\d,.]+|\b\d+(?:-\d+)*\b','NUM',t)
    words=t.split()
    return set(zip(words,words[1:],words[2:]))


def prepare(seed=20261115,test_fraction=.2):
    texts,refs=load_dataset();ids=sorted(texts)
    parent={i:i for i in ids}
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):parent[find(b)]=find(a)
    family_rows=defaultdict(list)
    for cid in ids:family_rows[refs[cid]['scenario_family']].append(cid)
    for cases in family_rows.values():
        for cid in cases[1:]:union(cases[0],cid)
    for branch in TEMPLATE_BRANCHES:
        cases=[c for family in branch for c in family_rows[family]]
        for cid in cases[1:]:union(cases[0],cid)
    exact=[];near=[];inconsistent=[];sets={i:shingles(texts[i]) for i in ids}
    masked={i:shingles(texts[i],True) for i in ids}
    for a,b in itertools.combinations(ids,2):
        ta=' '.join(texts[a].lower().split());tb=' '.join(texts[b].lower().split())
        literal=len(sets[a]&sets[b])/len(sets[a]|sets[b])
        similarity=len(masked[a]&masked[b])/len(masked[a]|masked[b])
        if ta==tb:
            exact.append([a,b]);union(a,b)
            if refs[a]['provisional_priority']!=refs[b]['provisional_priority']:inconsistent.append([a,b])
        if literal>=.94 or similarity>=.94:
            near.append(dict(case_a=a,case_b=b,literal_similarity=round(literal,6),masked_similarity=round(similarity,6),
                labels_differ=refs[a]['provisional_priority']!=refs[b]['provisional_priority']))
            union(a,b)
    if exact or inconsistent:raise ValueError('Exact duplicates or contradictory identical narratives need repair')
    components=defaultdict(list)
    for cid in ids:components[find(cid)].append(cid)
    groups=sorted(components.values(),key=lambda g:g[0])
    # Collect known provider exposure locally. It never enters provider state.
    exposed=set();exposure_files=[]
    for p in sorted((ROOT/'predictions').rglob('run_manifest.json')):
        manifest=json.loads(p.read_text())
        if manifest.get('mode')=='live':
            exposed.update(set(manifest.get('selected_case_ids',[]))&set(ids))
            exposure_files.append(str(p.relative_to(ROOT)))
    eligible=[g for g in groups if not(set(g)&exposed)]
    if len(eligible)>20:raise ValueError('Unexpected group count; bounded exact split search requires review')
    rng=random.Random(seed);rng.shuffle(eligible)
    totals=Counter(refs[i]['provisional_priority'] for i in ids)
    best=None
    # Exact subset search minimizes normalized class deviation plus sample-size deviation.
    for mask in range(1,1<<len(eligible)):
        candidate=[cid for j,g in enumerate(eligible) if mask&(1<<j) for cid in g]
        counts=Counter(refs[c]['provisional_priority'] for c in candidate)
        if any(counts[k]==0 or counts[k]>=totals[k] for k in LABELS):continue
        score=sum(abs(counts[k]-totals[k]*test_fraction)/totals[k] for k in LABELS)+abs(len(candidate)-len(ids)*test_fraction)/len(ids)
        key=(round(score,12),abs(len(candidate)-40),tuple(candidate))
        if best is None or key<best[0]:best=(key,sorted(candidate))
    if best is None:raise ValueError('No group-disjoint stratified split; collect more independent templates')
    test=best[1];development=sorted(set(ids)-set(test));testset=set(test)
    if any(bool(set(g)&testset) and not set(g)<=testset for g in groups):raise ValueError('Group leakage')
    group_map={cid:f'TEMPLATE-{n:02d}' for n,g in enumerate(groups,1) for cid in g}
    split=dict(seed=seed,target_test_fraction=test_fraction,development_ids=development,test_ids=test,
        group_by_case=group_map,group_count=len(groups),grouping='Generator scenario family + shared branch unions + literal/masked word-trigram Jaccard >=0.94 connected components',
        distributions={name:dict(Counter(refs[c]['provisional_priority'] for c in cases)) for name,cases in [('development',development),('test',test)]},
        scenario_distributions={name:dict(Counter(refs[c]['scenario_family'] for c in cases)) for name,cases in [('development',development),('test',test)]},
        known_live_exposed_ids=sorted(exposed),known_live_exposed_ids_in_test=sorted(exposed&testset),
        near_duplicate_cross_split_pairs=0,
        input_sha256={name:sha_file(DATA/name) for name in ['cases.jsonl','narratives.jsonl','annotations.jsonl','manifest.json']},
        frozen_sha256={name:sha_file(ROOT/name) for name in ['rubric.md','app/services/priority_classifier.py','app/schemas/priority_prediction.py']})
    audit=dict(case_count=len(ids),unique_ids=len(ids),unique_narratives=len(set(texts.values())),
        exact_duplicate_pairs=exact,identical_text_conflicting_labels=inconsistent,
        near_duplicate_threshold=.94,near_duplicate_pairs=near,
        near_duplicate_pairs_with_different_labels=sum(p['labels_differ'] for p in near),
        near_duplicate_interpretation='Masked amounts/dates can intentionally change priority. Different labels in these pairs are sensitivity cases, not automatically label errors.',
        operational_label_consistency='Stage 1 validator checks rubric triggers; no independent human label validation.',
        source_exposure_manifests=exposure_files,possible_test_contamination=True,
        known_manually_inspected_example_ids=['MD-SYN-0010','MD-SYN-0018','MD-SYN-0035','MD-SYN-0007','MD-SYN-0024','MD-SYN-0009'],
        known_manually_inspected_example_ids_in_test=sorted(set(['MD-SYN-0010','MD-SYN-0018','MD-SYN-0035','MD-SYN-0007','MD-SYN-0024','MD-SYN-0009'])&testset),
        contamination_notes=['No evidence of model fine-tuning or benchmark-driven Jev instruction changes; existing Jev implementation is frozen.',
            'Rubric authored before dataset generation; the same rubric produced provisional reference labels and both model instructions.',
            'Generator families and selected narratives were inspected during implementation; pre-split tests processed all 200 records.',
            'Known live-exposed groups excluded from test; undocumented external runs and manual exposure cannot be ruled out.',
            'This is an exploratory template-disjoint split, not a clean prospectively blinded holdout. Generate new expert-reviewed held-out templates after freezing instructions.'])
    return split,audit


def verify_freeze(split):
    for name,h in split['input_sha256'].items():
        if sha_file(DATA/name)!=h:raise ValueError('Dataset changed after split freeze')
    for name,h in split['frozen_sha256'].items():
        if sha_file(ROOT/name)!=h:raise ValueError('Jev/rubric changed after split freeze')
