"""Retrospective evaluation of the frozen Stage 3B pipeline on the original 200."""
import argparse
import fcntl
import hashlib
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.core.config import Settings
from app.services.priority_classifier import PrioritySettings
from benchmark.stage3b_pipeline import evidence
from scripts.generate_held_out_benchmark import inventory
from scripts.generate_stage1e_benchmark import digest, read_json, rows, write_json
from scripts.run_stage3b import FROZEN, append, canonical, now, predict
from scripts.run_stage3c import DEV, ROOT, frozen, prior_hashes, require

DATA = ROOT/'datasets/maryland_magi_adults/v0.1.0'
OUT = ROOT/'benchmark/original_200/v1.0.0'
STAGE3C = ROOT/'benchmark/stage3c/v1.0.0'


def prepare():
    cfg,prompts,versions=frozen()
    manifest=read_json(DATA/'manifest.json')
    require(all(digest(DATA/f)==h for f,h in manifest['output_sha256'].items()),'Original dataset changed')
    tracks=(rows(DATA/f'{name}.jsonl') for name in ('cases','narratives','annotations'))
    payloads,refs,overhead={}, {}, {}
    catalog=read_json(FROZEN/'maryland_magi_rules.json')
    for c,n,a in zip(*tracks,strict=True):
        cid=c['case_id']
        require(cid==n['case_id']==a['case_id'] and cid not in refs,'Original IDs differ')
        start=time.perf_counter()
        payloads[cid]=evidence(n['narrative'],c['record']['as_of_date'],catalog)
        overhead[cid]=(time.perf_counter()-start)*1000
        refs[cid]=a
    require(len(refs)==200,'Expected exactly 200 original cases')
    hashes={cid:hashlib.sha256(canonical(p).encode()).hexdigest() for cid,p in payloads.items()}
    scope=prior_hashes() | {f'benchmark/stage3c/v1.0.0/{k}':v for k,v in inventory(STAGE3C).items()}
    specification=dict(dataset_manifest_sha256=digest(DATA/'manifest.json'),source_hashes=scope,
        frozen_stage3b_sha256=digest(DEV/'frozen_manifest.json'),returned_models=versions,
        config=cfg,prompts=prompts,payload_sha256=hashes,
        references=Counter(a['provisional_priority'] for a in refs.values()))
    return specification,payloads,refs,overhead


def run(report_only=False):
    spec,payloads,refs,overhead=prepare()
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'.run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        file=OUT/'manifest.json'
        if file.exists():
            require(read_json(file)==spec,'Retrospective manifest changed')
        else:
            require(not report_only,'No checkpoint found')
            write_json(file,spec)
            write_json(OUT/'execution_inputs.json',dict(payloads=payloads,preprocessing_ms=overhead))
        if not report_only:
            keys={'jev':PrioritySettings().api_key.get_secret_value(),'llm':Settings().openai_api_key.get_secret_value()}
            require(all(keys.values()),'Missing provider credentials')
            def lane(model):
                path=OUT/f'raw_{model}.jsonl'
                old=rows(path) if path.exists() else []
                done={r['case_id'] for r in old}
                require(len(done)==len(old) and all(r['payload_sha256']==spec['payload_sha256'][r['case_id']]
                        for r in old),'Bad checkpoint')
                def call(cid):
                    r=predict(model,cid,payloads[cid],spec['config'],spec['prompts'],keys[model])
                    require(r.get('returned_model') in (None,spec['returned_models'][model]),'Returned model changed')
                    return r
                pending=sorted(payloads.keys()-done)
                with path.open('a',encoding='utf-8') as log:
                    if pending and not done:
                        first=call(pending.pop(0))
                        append(log,first)
                        print(model,'first case',first.get('error','ok'),flush=True)
                        if first.get('http_status') in (401,403,404):
                            return
                        done.add(first['case_id'])
                    with ThreadPoolExecutor(max_workers=3) as pool:
                        for index,result in enumerate(as_completed([pool.submit(call,c) for c in pending]),len(done)+1):
                            append(log,result.result())
                            if index%50==0:
                                print(model,index,flush=True)
            start=time.perf_counter()
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lane,keys))
            with (OUT/'execution_sessions.jsonl').open('a') as log:
                append(log,dict(finished_at=now(),elapsed_seconds=time.perf_counter()-start))
        require(prepare()[0]==spec,'Frozen inputs or earlier artifacts changed')
        from benchmark.original_200_report import report
        report(OUT,refs,spec)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report-only',action='store_true')
    run(parser.parse_args().report_only)
