"""Gate and run deadline-extraction regression on the unchanged Stage 3D corpus."""
import argparse
import csv
import fcntl
import hashlib
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.core.config import Settings
from app.services.priority_classifier import PrioritySettings
from benchmark.stage1d.policy import clock_findings, policy_findings
from benchmark.stage3e_extractor import evidence
from benchmark.stage2_report import csv_write
from scripts.generate_maryland_dataset import digest
from scripts.generate_stage1e_benchmark import read_json, rows, write_json
from scripts.run_stage3b import FROZEN, append, canonical, now, predict
from scripts.run_stage3c import DEV, ROOT, frozen, require
from scripts.run_stage3d import OUT as STAGE3D, integrity as verify_stage3d

OUT=ROOT/'benchmark/stage3e/regression/v1.0.0'


def prepare():
    config,prompts,models=frozen()
    manifest=read_json(STAGE3D/'manifest.json')
    verify_stage3d(manifest)
    audit=ROOT/'benchmark/stage3e/diagnosis/v1.0.0/deadline_extraction_audit.csv'
    with audit.open(newline='',encoding='utf-8') as file:
        prior={r['case_id']:r for r in csv.DictReader(file)}
    old=read_json(STAGE3D/'execution_inputs.json')
    catalog=read_json(FROZEN/'maryland_magi_rules.json')
    cases=rows(STAGE3D/'cases.jsonl')
    payloads={}
    comparisons=[]
    counts=defaultdict(Counter)
    start=time.perf_counter()
    preprocessing=0
    for c in cases:
        cid=c['case_id']
        began=time.perf_counter()
        p=evidence(c['narrative'],c['assessment_date'],catalog)
        preprocessing+=time.perf_counter()-began
        payloads[cid]=p
        require(set(p)=={'narrative','assessment_date','extracted_facts','policy_findings'}
                and p['policy_findings']==old['payloads'][cid]['policy_findings']
                and not re.search(r'\b(?:P[123]_[A-Z]+|[UTR][1-4])\b|reference_priority|reference_rationale|contrast_id',
                                  canonical(p)),'Unexpected provider data or reference leak')
        clocks=clock_findings(c,policy_findings(c,catalog))
        operative=[k for k in clocks if k['status']=='operative']
        expected=min((k['date'] for k in operative),default=None)
        old_date=old['payloads'][cid]['extracted_facts']['operative_deadline']['value']
        f=p['extracted_facts']
        new_date=f['operative_deadline']['value']
        require((expected or '')==prior[cid]['expected_deadline'] and (old_date or '')==prior[cid]['extracted_deadline'],
                'Diagnosis or deadline reference mismatch')
        g=counts[c['style']]
        g.update({'cases':1,'reference_deadlines':expected is not None,'baseline_matches':expected is not None and old_date==expected,
            'correct_deadlines':expected is not None and new_date==expected,'returned_deadlines':new_date is not None,
            'false_positive':new_date is not None and new_date!=expected,'false_negative':expected is not None and new_date!=expected,
            'unresolved':f['deadline_link_unresolved'],'competing_cases':len(operative)>1,
            'competing_earliest_correct':len(operative)>1 and expected==new_date,
            'competing_all_dates_retained':len(operative)>1 and {x['date'] for x in operative}==
                {k['date'] for k in f['deadline_candidates'] if k['task_link']},
            'linked_reference_date':expected is not None and any(k['date']==expected and k['task_link'] for k in f['deadline_candidates']),
            'p1_correct_urgent_deadline':c['reference_priority']=='P1_URGENT' and expected is not None and expected==new_date
                                         and f['days_remaining']['value']<=7})
        comparisons.append(dict(case_id=cid,wording=c['style'],reference_priority=c['reference_priority'],
            reference_deadline=expected,baseline_deadline=old_date,revised_deadline=new_date,
            candidate_links=f['deadline_candidates'],unresolved=f['deadline_link_unresolved']))
    totals=Counter()
    for group in counts.values():
        totals.update(group)
    require(len(cases)==len(payloads)==200 and totals['reference_deadlines']==191 and totals['baseline_matches']==45,
            'Baseline scope/recall changed')
    require([(counts[s]['baseline_matches'],counts[s]['reference_deadlines']) for s in
             ('action_date','agency','by_date')]==[(0,64),(40,63),(5,64)],'Baseline format counts changed')
    baseline=read_json(STAGE3D/'metrics.json')
    for model,correct in [('jev',44),('llm',57)]:
        require(baseline['providers'][model]['raw']['confusion_matrix']['counts'][0][0]==correct,
                'Baseline model P1 count changed')
    recall=totals['correct_deadlines']/totals['reference_deadlines']
    precision=totals['correct_deadlines']/totals['returned_deadlines'] if totals['returned_deadlines'] else 0.
    require(recall>=.95 and not totals['false_positive'],'Offline extraction gate failed')
    result=dict(totals=totals,by_format=counts,deadline_recall=recall,deadline_precision=precision,
                elapsed_seconds=time.perf_counter()-start)
    sources=['benchmark/stage3e_extractor.py','scripts/run_stage3e.py','tests/test_stage3e_extractor.py']
    spec=dict(extractor_version='1.0.0',rubric_version='0.2.0',policy_catalog_version='0.1.0',models=models,
              baseline_sha256=digest(STAGE3D/'metrics.json'),dataset_sha256=digest(STAGE3D/'cases.jsonl'),
              frozen_stage3b_sha256=digest(DEV/'frozen_manifest.json'),
              source_sha256={s:digest(ROOT/s) for s in sources},
              payload_sha256={cid:hashlib.sha256(canonical(p).encode()).hexdigest() for cid,p in payloads.items()})
    OUT.mkdir(parents=True,exist_ok=True)
    freeze=OUT/'manifest.json'
    if freeze.exists():
        require(read_json(freeze)['specification']==spec,'Frozen regression inputs changed')
    else:
        checked=subprocess.run([sys.executable,'-m','pytest','-q','tests/test_stage3e_extractor.py',
                               'tests/test_stage3b_pipeline.py','tests/test_stage1e_benchmark.py'],
                              cwd=ROOT,capture_output=True,text=True)
        (OUT/'test_results.txt').write_text(checked.stdout+checked.stderr)
        require(checked.returncode==0,'Safety or regression tests failed')
        write_json(OUT/'extraction_metrics.json',result)
        csv_write(OUT/'deadline_regression.csv',tuple(comparisons[0]),comparisons)
        write_json(OUT/'execution_inputs.json',dict(payloads=payloads,payload_sha256=spec['payload_sha256'],
                   config=config,prompts=prompts,preprocessing_seconds=preprocessing))
        write_json(freeze,dict(specification=spec,frozen_at=now(),test_results_sha256=digest(OUT/'test_results.txt'),
                   extraction_metrics_sha256=digest(OUT/'extraction_metrics.json'),
                   input_sha256=digest(OUT/'execution_inputs.json')))
    require(all(digest(OUT/file)==read_json(freeze)[key] for file,key in (
        ('test_results.txt','test_results_sha256'),('extraction_metrics.json','extraction_metrics_sha256'),
        ('execution_inputs.json','input_sha256'))),'Offline evidence changed')
    return cases,manifest,config,prompts,payloads,spec


def run(mode):
    cases,manifest,config,prompts,payloads,spec=prepare()
    if mode=='freeze':
        return
    if mode=='live':
        with (OUT/'.run.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            execute(config,prompts,payloads,spec)
    verify_stage3d(manifest)
    from benchmark.stage3e_report import report
    report(OUT,cases,spec)


def execute(config,prompts,payloads,spec):
    keys={'jev':PrioritySettings().api_key.get_secret_value(),'llm':Settings().openai_api_key.get_secret_value()}
    require(all(keys.values()),'Provider credentials missing')
    hashes=spec['payload_sha256']
    def lane(model):
        path=OUT/f'raw_{model}.jsonl'
        prior=rows(path) if path.exists() else []
        done={r['case_id'] for r in prior}
        require(len(done)==len(prior) and all(r['payload_sha256']==hashes[r['case_id']] for r in prior),'Checkpoint drift')
        pending=sorted(payloads.keys()-done)
        def call(cid):
            r=predict(model,cid,payloads[cid],config,prompts,keys[model])
            require(r.get('returned_model') in (None,spec['models'][model]),'Unexpected returned model')
            return r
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
