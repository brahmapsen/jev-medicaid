"""Freeze and evaluate fresh Stage 3C cases using the unchanged Stage 3B pipeline."""
import argparse
import fcntl
import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.services.priority_classifier import PrioritySettings
from benchmark.stage1d.scenarios import PRIORITIES, SCENARIO_TYPES
from benchmark.stage3b_pipeline import evidence
from benchmark.stage3c_cases import FAMILIES, SEED, VERSION, build
from scripts.generate_held_out_benchmark import inventory, normalized, overlap
from scripts.generate_stage1e_benchmark import RELEASE, historical, read_json, rows, write_json, write_jsonl
from scripts.run_stage3b import FROZEN, OUT as DEV, ROOT, append, canonical, frozen_inputs, now, predict
from scripts.generate_maryland_dataset import digest

OUT = ROOT/'benchmark/stage3c/v1.0.0'
DATASET='validation_cases.jsonl'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen():
    spec = read_json(DEV/'frozen_manifest.json')
    require(all(digest(DEV / p)==h for p,h in read_json(DEV/'configuration_sha256.json').items()),'Configuration hashes differ')
    for path, key in (
        (ROOT/'scripts/run_stage3b.py','script_sha256'), (ROOT/'benchmark/stage3b_pipeline.py','pipeline_sha256'),
        (FROZEN/'rubric.md','rubric_sha256'), (FROZEN/'maryland_magi_rules.json','policy_sha256'),
        (RELEASE/'manifest.json','dataset_sha256'),
    ):
        require(digest(path)==spec[key],f'Frozen source changed: {path}')
    config,prompts = frozen_inputs()
    require((config,prompts)==(spec['config'],spec['prompts']),'Frozen configuration mismatch')
    returned = {}
    for name in ('jev','llm'):
        versions = {r['returned_model'] for r in rows(DEV/f'raw_{name}.jsonl') if r.get('returned_model')}
        require(len(versions)==1,'Unexpected Stage 3B model versions')
        returned[name] = versions.pop()
    return config,prompts,returned


def prior_hashes():
    paths = ['benchmark/stage1e','benchmark/stage1d','benchmark/stage2','benchmark/stage3a','benchmark/stage3b',
             'benchmark/held_out','datasets/maryland_magi_adults/v0.1.0','evaluation']
    return {f'{folder}/{name}':sha for folder in paths for name,sha in inventory(ROOT/folder).items()}


def audit(cases, catalog):
    require(len(cases)==200 and len({c['case_id'] for c in cases})==200,'Case count/uniqueness')
    require(Counter(c['reference_priority'] for c in cases)==dict(zip(PRIORITIES,(67,66,67),strict=True)),'Priority balance')
    require({s for c in cases for s in c['scenario_types']}==set(SCENARIO_TYPES),'Scenario coverage')
    old,old_tasks,olds,counts = historical()
    previous = rows(RELEASE/'cases.jsonl')
    old.update({f'stage1e/{c["case_id"]}':c['narrative'] for c in previous})
    old_tasks.update({f'stage1e/{c["case_id"]}':c['tasks'][0]['description'] for c in previous})
    olds.update(a['scenario_template'] for a in rows(RELEASE/'annotations.jsonl'))
    counts['stage1e']=len(previous)
    new = {c['case_id']:c['narrative'] for c in cases}
    require(len(set(map(normalized,new.values())))==200 and not set(map(normalized,new.values()))&set(map(normalized,old.values())),
            'Exact narrative duplicate')
    require(not olds & FAMILIES.keys(),'Reused family IDs')
    tasks = {c['case_id']:c['tasks'][0]['description'] for c in cases}
    require(not set(map(normalized,tasks.values()))&set(map(normalized,old_tasks.values())), 'Exact task template duplicate')
    comparison = {
        'full_narrative':overlap(old,new,3,.45),
        'pending_action':overlap(old_tasks,tasks,2,.45),
        'core_episode':overlap(old,{c['case_id']:c['synthetic_episode'] for c in cases},3,.45),
    }
    require(not any(result['flagged_pairs'] for result in comparison.values()),'Near duplicate flags')
    for c in cases:
        text = c['narrative']
        codes = c['criterion_ids']
        require(c['assessment_date']==catalog['researched_on'] and c['assessment_date'] in text,'Unsupported assessment date')
        require(len(c['scenario_types'])>=2 and c['tasks'][0]['state']=='pending'
                and c['tasks'][0]['description'] in text,'Missing primary task')
        require(all(x['date'] in text for x in c['clocks']), 'Clock missing from narrative')
        require(('U1' not in codes and 'T1' not in codes) or (
            ('must finish the action described below for that renewal' in text or
            'must be finished for the pending application determination' in text)),'Deadline link missing')
        require('U2' not in codes or 'pending correction can address the interruption' in text,'Gap action missing')
        require('U3' not in codes or 'coverage verification prevents delivery of the refill' in text,'Blocked refill missing')
        require(not c['completion_barriers'] or ('still prevents completion' in text or
                'document channel is working' in text),'Barrier evidence missing')
        require(all(f['status'] in {'historical_reference','before_effective_date','dated_policy_in_scope'}
                    for f in c['policy_references']), 'Unsupported policy scope')
    return dict(earlier_case_counts=counts, exact_duplicates=0, reused_family_ids=0,
                similarities=comparison, family_count=len(FAMILIES), narrative_checks=len(cases),
                criterion_counts=Counter(c['criterion_ids'][0] for c in cases),
                primary_scenarios=Counter(c['primary_scenario'] for c in cases))


def prepare():
    config,prompts,returned = frozen()
    cat=read_json(FROZEN/'maryland_magi_rules.json')
    OUT.mkdir(parents=True,exist_ok=True)
    manifest_path=OUT/'manifest.json'
    if not manifest_path.exists():
        start=datetime.now(ZoneInfo('America/New_York')).isoformat()
        cases=build(cat)
        details=audit(cases,cat)
        write_jsonl(OUT/DATASET,cases)
        write_json(manifest_path,dict(version='1.0.0',generator_version=VERSION,seed=SEED,generation_started_at=start,
            frozen_at=datetime.now(ZoneInfo('America/New_York')).isoformat(),case_count=200,
            rubric_version='0.2.0',policy_catalog_version='0.1.0',dataset_sha256=digest(OUT/DATASET),
            frozen_stage3b_manifest_sha256=digest(DEV/'frozen_manifest.json'),
            source_sha256={p:digest(ROOT/p) for p in ('benchmark/stage3c_cases.py','scripts/run_stage3c.py',
                'benchmark/stage1d/policy.py','benchmark/stage1d/scenarios.py','scripts/generate_stage1d_development.py',
                'scripts/generate_stage1e_benchmark.py','scripts/generate_held_out_benchmark.py')},
            requested_models={m:c['model'] for m,c in config.items()},expected_returned_models=returned,
            prior_sha256=prior_hashes(),audit=details))
    manifest=read_json(manifest_path)
    integrity(manifest)
    return config,prompts,returned,cat,rows(OUT/DATASET),manifest


def integrity(manifest):
    require(digest(OUT/DATASET)==manifest['dataset_sha256'],'Dataset changed')
    require(digest(DEV/'frozen_manifest.json')==manifest['frozen_stage3b_manifest_sha256'],'Stage 3B configuration changed')
    require(prior_hashes()==manifest['prior_sha256'],'Prior artifacts changed')
    require(all(digest(ROOT/p)==h for p,h in manifest['source_sha256'].items()),'Generation/adapter code changed')


def run(offline=False):
    config,prompts,returned,cat,cases,manifest=prepare()
    if offline:
        return
    payloads={}
    timings={}
    for case in cases:
        start=time.perf_counter()
        cid=case['case_id']
        payloads[cid]=evidence(case['narrative'],case['assessment_date'],cat)
        timings[cid]=(time.perf_counter()-start)*1000
        require(set(payloads[cid])=={'narrative','assessment_date','extracted_facts','policy_findings'}
                and not any(s in canonical(payloads[cid]) for s in ('reference_priority','reference_rationale','scenario_template')),
                'Reference leakage')
    keys={'jev':PrioritySettings().api_key.get_secret_value(),'llm':Settings().openai_api_key.get_secret_value()}
    require(all(keys.values()),'Missing provider credentials')
    payload_hash={cid:hashlib.sha256(canonical(p).encode()).hexdigest() for cid,p in payloads.items()}
    def lane(provider):
        path=OUT/f'raw_{provider}.jsonl'
        prior=rows(path) if path.exists() else []
        done={r['case_id'] for r in prior}
        require(len(prior)==len(done) and all(r['payload_sha256']==payload_hash[r['case_id']] for r in prior),'Bad checkpoint')
        pending=sorted(payloads.keys()-done)
        def request(cid):
            result=predict(provider,cid,payloads[cid],config,prompts,keys[provider])
            observed=result.get('returned_model')
            require(observed is None or observed==returned[provider],f'Provider returned a different version: {observed}')
            return result
        with path.open('a',encoding='utf-8') as file:
            if pending and not done:
                first=request(pending.pop(0))
                append(file,first)
                print(provider,'connectivity',first.get('error','ok'),flush=True)
                if first.get('http_status') in (401,403,404):
                    return
                done.add(first['case_id'])
            with ThreadPoolExecutor(max_workers=3) as pool:
                for n,f in enumerate(as_completed([pool.submit(request,cid) for cid in pending]),len(done)+1):
                    append(file,f.result())
                    if n%50==0:
                        print(provider,n,flush=True)
    with (OUT/'.run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        write_json(OUT/'execution_inputs.json',dict(payloads=payloads,payload_sha256=payload_hash,
                   extraction_policy_ms=timings,config=config,prompts=prompts))
        start=time.perf_counter()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lane,keys))
        with (OUT/'execution_sessions.jsonl').open('a') as file:
            append(file,dict(finished_at=now(),elapsed_seconds=time.perf_counter()-start))
        integrity(manifest)
        from benchmark.stage3c_report import report
        report(OUT,cases,manifest)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze-only',action='store_true')
    run(parser.parse_args().freeze_only)
