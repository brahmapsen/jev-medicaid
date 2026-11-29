"""Freeze or run the Stage 3D comparison without modifying the Stage 3B pipeline."""
import argparse
import fcntl
import hashlib
import re
import runpy
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.services.priority_classifier import PrioritySettings
from benchmark.stage1d.policy import clock_findings, policy_findings
from benchmark.stage1d.scenarios import PRIORITIES, SCENARIO_TYPES
from benchmark.stage3b_pipeline import evidence
from scripts.generate_held_out_benchmark import inventory, normalized, overlap
from scripts.generate_stage1d_development import expected_priority
from scripts.generate_stage1e_benchmark import RELEASE, historical, read_json, rows, write_json, write_jsonl
from scripts.run_stage3b import FROZEN, append, canonical, now, predict
from scripts.run_stage3c import DEV, ROOT, frozen, prior_hashes, require
from scripts.generate_maryland_dataset import digest

OUT=ROOT/'benchmark/stage3d/v1.0.0'
GEN=OUT/'generator.py'
STAGE3C=ROOT/'benchmark/stage3c/v1.0.0'
OLD_RUN=ROOT/'benchmark/original_200/v1.0.0'


def preserved():
    return prior_hashes() | {f'{p.relative_to(ROOT)}/{k}':v for p in (STAGE3C,OLD_RUN) for k,v in inventory(p).items()}


def audit(cases,catalog,gen):
    dist=Counter(c['reference_priority'] for c in cases)
    require(len(cases)==200 and dist==dict(zip(PRIORITIES,(67,66,67),strict=True)), 'Targets')
    require(len({c['case_id'] for c in cases})==200,'Duplicate case ID')
    require({tag for c in cases for tag in c['scenario_types']}==set(SCENARIO_TYPES),'Scenario coverage')
    old,actions,families,counts=historical()
    for name,path in (('stage1e',RELEASE/'cases.jsonl'),('stage3c',STAGE3C/'validation_cases.jsonl')):
        previous=rows(path)
        old.update({f'{name}/{c["case_id"]}':c['narrative'] for c in previous})
        actions.update({f'{name}/{c["case_id"]}':c['tasks'][0]['description'] for c in previous})
        labels=rows(RELEASE/'annotations.jsonl') if name=='stage1e' else previous
        families.update(c['scenario_template'] for c in labels)
        counts[name]=len(previous)
    new={c['case_id']:c['narrative'] for c in cases}
    exact=set(map(normalized,new.values()))
    require(len(exact)==200 and not exact&set(map(normalized,old.values())),'Exact duplicates')
    require(not families&gen['FAMILIES'].keys(),'Reused family')
    new_actions={c['case_id']:c['tasks'][0]['description'] for c in cases}
    require(not set(map(normalized,new_actions.values()))&set(map(normalized,actions.values())),'Exact reused action')
    similarity=overlap(old,new,3,.45)
    action=overlap(actions,new_actions,2,.45)
    require(not similarity['flagged_pairs'] and not action['flagged_pairs'],'Near-duplicate flags')
    groups=defaultdict(list)
    style_by_label=defaultdict(Counter)
    for c in cases:
        text=c['narrative']
        require(3<=len(re.split(r'(?<=[.!?])\s+',text))<=6,'Sentence count')
        require(not re.search(r'\b(?:P[123]|[UTR][1-4])(?:_[A-Z]+)?\b|urgent case|high priority|routine case',text,re.I),'Label leakage')
        require(text==gen['render'](c) and c['assessment_date']==catalog['researched_on']
                and c['assessment_date'] in text,'Render or assessment date mismatch')
        expected_status='current coverage is interrupted' in text
        require(expected_status==(c['coverage_status']=='interrupted') and
                (not expected_status or c['coverage_remedy_task_id'] and 'pending correction can address it' in text),
                'Unsupported coverage consequence')
        require(all(cl['date'] is None or cl['date'] in text for cl in c['clocks']),'Missing clock')
        require(all(a['date'] in text and (('prevents delivery' in text)==a['blocked'])
                    for a in c['access_events']),'Incorrect access evidence')
        require(c['tasks'][0]['state']=='pending' and c['tasks'][0]['description'].casefold() in text.casefold(),'Pending action missing')
        require(('was completed' in text)==any(t['state']=='completed' for t in c['tasks']),'Completion state mismatch')
        require(not c['completion_barriers'] or ('no workable submission channel' in text)==c['barrier_open'],'Barrier mismatch')
        findings=policy_findings(c,catalog)
        require(all(f['status'] in ('historical_reference','before_effective_date','dated_policy_in_scope') for f in findings),
                'Invalid effective-date scope')
        require(c['policy_references']==[{k:f[k] for k in ('rule_id','version','effective_date','status')} for f in findings],
                'Policy reference drift')
        clocks=clock_findings(c,findings)
        ref=dict(c,coverage_status='documented_gap' if c['coverage_status']=='interrupted' else 'no_gap_established')
        require(expected_priority(ref,clocks)==(c['reference_priority'],c['criterion_ids']), 'Rubric consistency')
        if c['contrast_id']:
            groups[c['contrast_id']].append(c)
        style_by_label[c['style']][c['reference_priority']]+=1
    date_only=0
    for group in groups.values():
        require(len(group)==3 and {c['reference_priority'] for c in group}==set(PRIORITIES)
                and len({(c['family'],c['style'],c['contact_log_date']) for c in group})==1,'Invalid matched contrast')
        if gen['FAMILIES'][group[0]['family']][2] in {'clock','competing'}:
            require(all(c['criterion_ids'][0] in {'U1','T1','R1'} for c in group),'Clock contrast did not isolate time band')
            date_only+=1
    require(len(groups)==66 and date_only>0,'Missing controlled contrasts')
    return dict(priority_distribution=dist, prior_counts=counts, narrative_similarity=similarity,
                action_similarity=action, exact_duplicates=0,reused_families=0, cases_validated=200,
                contrasts=len(groups),deadline_band_contrasts=date_only,styles=style_by_label,
                scenario_counts=Counter(tag for c in cases for tag in c['scenario_types']),
                family_counts=Counter(c['family'] for c in cases),
                single_factor=sum(len(c['scenario_types'])==1 for c in cases),
                multi_factor=sum(len(c['scenario_types'])>1 for c in cases))


def prepare():
    config,prompts,versions=frozen()
    catalog=read_json(FROZEN/'maryland_magi_rules.json')
    path=OUT/'manifest.json'
    if not path.exists():
        started=datetime.now(ZoneInfo('America/New_York')).isoformat()
        gen=runpy.run_path(str(GEN))
        cases=list(gen['generate'](catalog))
        details=audit(cases,catalog,gen)
        require(cases==list(gen['generate'](catalog)),'Generator not reproducible')
        write_jsonl(OUT/'cases.jsonl',cases)
        write_json(path,dict(version='1.0.0',generator=GEN.name,generator_version=gen['VERSION'],seed=gen['SEED'],
            generation_started_at=started,frozen_at=datetime.now(ZoneInfo('America/New_York')).isoformat(),
            rubric_version='0.2.0',policy_catalog_version='0.1.0',returned_models=versions,
            frozen_stage3b_manifest_sha256=digest(DEV/'frozen_manifest.json'),
            source_sha256={'benchmark/stage3d/v1.0.0/generator.py':digest(GEN),'scripts/run_stage3d.py':digest(__file__)},
            dataset_sha256=digest(OUT/'cases.jsonl'),prior_sha256=preserved(),audit=details))
    manifest=read_json(path)
    integrity(manifest)
    return config,prompts,catalog,rows(OUT/'cases.jsonl'),manifest


def integrity(manifest):
    require(manifest['dataset_sha256']==digest(OUT/'cases.jsonl') and manifest['prior_sha256']==preserved(),
            'Frozen cases or earlier files changed')
    require(manifest['frozen_stage3b_manifest_sha256']==digest(DEV/'frozen_manifest.json') and
            all(h==digest(ROOT/p) for p,h in manifest['source_sha256'].items()),'Frozen code or configuration changed')


def run(mode):
    config,prompts,catalog,cases,manifest=prepare()
    if mode=='freeze':
        return
    if mode=='live':
        with (OUT/'.run.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            execute(config,prompts,catalog,cases,manifest)
    integrity(manifest)
    from benchmark.stage3d_report import report
    report(OUT,cases,manifest)


def execute(config,prompts,catalog,cases,manifest):
    start=time.perf_counter()
    payloads={c['case_id']:evidence(c['narrative'],c['assessment_date'],catalog) for c in cases}
    prep=time.perf_counter()-start
    hashes={i:hashlib.sha256(canonical(p).encode()).hexdigest() for i,p in payloads.items()}
    require(all(set(p)=={'narrative','assessment_date','extracted_facts','policy_findings'} for p in payloads.values()),
            'Unexpected provider fields')
    require(not any(re.search(r'\b(?:P[123]_[A-Z]+|[UTR][1-4])\b|reference_priority|reference_rationale|contrast_id',
                              canonical(p)) for p in payloads.values()),'Model input leak')
    path=OUT/'execution_inputs.json'
    if path.exists():
        require(read_json(path)['payload_sha256']==hashes,'Input drift')
    else:
        write_json(path,dict(payloads=payloads,payload_sha256=hashes,config=config,prompts=prompts,
                             preprocessing_seconds=prep))
    keys={'jev':PrioritySettings().api_key.get_secret_value(),'llm':Settings().openai_api_key.get_secret_value()}
    require(all(keys.values()),'Provider credentials missing')
    def lane(model):
        path=OUT/f'raw_{model}.jsonl'
        prior=rows(path) if path.exists() else []
        done={r['case_id'] for r in prior}
        require(len(done)==len(prior) and all(r['payload_sha256']==hashes[r['case_id']] for r in prior),'Checkpoint drift')
        pending=sorted(payloads.keys()-done)
        def call(cid):
            result=predict(model,cid,payloads[cid],config,prompts,keys[model])
            require(result.get('returned_model') in (None,manifest['returned_models'][model]),'Unexpected model version')
            return result
        with path.open('a',encoding='utf-8') as file:
            if pending and not done:
                first=call(pending.pop(0))
                append(file,first)
                print(model,'connectivity',first.get('error','ok'),flush=True)
                if first.get('http_status') in (401,403,404):
                    return
                done.add(first['case_id'])
            with ThreadPoolExecutor(max_workers=3) as pool:
                for n,f in enumerate(as_completed([pool.submit(call,cid) for cid in pending]),len(done)+1):
                    append(file,f.result())
                    if n%50==0:
                        print(model,n,flush=True)
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lane,keys))
    with (OUT/'execution_sessions.jsonl').open('a') as file:
        append(file,dict(finished_at=now(),elapsed_seconds=time.perf_counter()-start))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--freeze-only',action='store_true')
    group.add_argument('--report-only',action='store_true')
    args=parser.parse_args()
    run('freeze' if args.freeze_only else 'report' if args.report_only else 'live')
