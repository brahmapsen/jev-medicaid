"""Stage 3B provider execution. One fixed development candidate, durable checkpoints."""
import argparse
import fcntl
import hashlib
import json
import math
import random
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Literal

from langchain_openai import ChatOpenAI
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict
from typesafe_sdk import Choice, RetryPolicy, TypeSafeClient

from app.core.config import Settings
from app.services.priority_classifier import LABELS, PrioritySettings, validate_choice
from benchmark.stage3b_pipeline import CRITERIA, REVIEW, evidence, route
from scripts.generate_stage1e_benchmark import RELEASE, digest, read_json, rows, write_json
from scripts.run_stage2_benchmark import RATES, append, canonical, estimated_cost, now

ROOT = RELEASE.parents[2]
OUT = ROOT / 'benchmark/stage3b/v1.0.0'
FROZEN = RELEASE / 'frozen'
REVIEW_LABEL = Literal['none','material_policy_uncertainty','missing_information','conflicting_evidence',
                       'ambiguous_deadline','accommodation_needed','access_needs_confirmation','alternate_pathway']
CRITERION = Literal['U1','U2','U3','T1','T2','T3','T4','R1','unknown']


class Decision(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    priority: Literal['P1_URGENT','P2_PRIORITY','P3_ROUTINE']
    criterion: CRITERION
    rationale: str
    confidence: float
    review_reason: REVIEW_LABEL
    missing_information: list[str]


COMMON = """Rank the unfinished administrative task using rubric v0.2.0. Use narrative and extracted facts as evidence, and keep historical policy context separate from operative case requirements. Examine U1, U2 and U3 before any P2 consideration. A supported U1 deadline within seven calendar days or overdue wins even if conflict, a barrier or a record correction is also present. Distinguish operative dates linked to unfinished work from closed, superseded or incidental dates. An unlinked calendar date does not establish U1. Check for ordinary work and use P3 when all urgent and priority triggers are absent. Policy uncertainty alone is not urgency. Reference the evidence supporting the winning criterion.

Special review is an independent decision. Choose none unless a particular unresolved, material problem or rubric special-review condition is evidenced. Specific accommodation, urgent access confirmation, an alternate pathway, a material policy issue, conflicting evidence or missing facts can warrant review. Generic administrative attention and a pending task do not automatically warrant special review. Keep work-reporting requirements and consequences unresolved unless verified for this person and date."""
LLM_SUFFIX = ('Return the priority, supporting criterion, short case-specific evidence rationale, '
              'self-assessed confidence from 0 to 1, one review reason or none, and a list of missing facts that matter. '
              'Use an empty list when nothing material is missing. Do not decide eligibility.')


def frozen_inputs():
    manifest = read_json(RELEASE / 'manifest.json')
    if not all(digest(RELEASE / f) == h for f,h in manifest['output_sha256'].items()):
        raise ValueError('Stage 1E data hash mismatch')
    config = read_json(FROZEN / 'arm-b.json')
    scopes = {m: config[m] for m in ('jev','llm')}
    rubric = (FROZEN / 'rubric.md').read_text()
    common = COMMON + '\n\n' + rubric
    prompts = dict(jev_priority=common, jev_criterion=common+'\nSelect the strongest evidenced criterion.',
                   jev_review=common+'\nSelect the most specific supported review reason or none.',
                   llm_system=common+'\n'+LLM_SUFFIX)
    return scopes, prompts


def partitions(refs):
    strata = defaultdict(list)
    for cid, ref in refs.items():
        strata[ref['provisional_priority'], ref['primary_scenario']].append(cid)
    rng = random.Random(2026112301)
    assigned = {}
    for key, ids in sorted(strata.items()):
        ids = sorted(ids)
        rng.shuffle(ids)
        n = len(ids)//3
        assigned.update({cid: 'internal_check' if i < n else 'development' for i,cid in enumerate(ids)})
    return assigned


def model_call(provider, payload, config, prompts, key):
    c = config[provider]
    if provider == 'jev':
        with TypeSafeClient(api_key=key, model=c['model'], timeout=c['timeout_seconds'],
                            retry=RetryPolicy(max_retries=0)) as client:
            result = client.system_one(state=payload, questions={
                'priority': Choice(instructions=prompts['jev_priority'], criteria=c['priority_criteria']),
                'criterion': Choice(instructions=prompts['jev_criterion'], criteria=CRITERIA),
                'review': Choice(instructions=prompts['jev_review'], criteria=REVIEW),
            })
        p, confidence, probs = validate_choice(result.choices['priority'], LABELS)
        criterion, _, _ = validate_choice(result.choices['criterion'], tuple(CRITERIA))
        review, rconf, _ = validate_choice(result.choices['review'], tuple(REVIEW))
        fact_names = {'U1':'operative_deadline','U2':'coverage_interruption_or_risk','U3':'current_access_interruption',
                      'T1':'operative_deadline','T2':'missing_or_conflicting_fact','T3':'task_completion_barrier',
                      'T4':'household_or_income_change','R1':'pending_task'}
        selected_fact = payload['extracted_facts'].get(fact_names.get(criterion), {})
        rationale = CRITERIA[criterion]
        if selected_fact.get('evidence'):
            rationale += f" — {selected_fact['evidence']}"
        missing = [name for name in ('pending_task','operative_deadline') if
                   payload['extracted_facts'][name]['value'] is None]
        return dict(predicted_priority=p, confidence=confidence, criterion=criterion, rationale=rationale,
                    model_review_reason=review, review_confidence=rconf, missing_information=missing,
                    priority_tie=sum(math.isclose(x, probs[p],abs_tol=1e-9) for x in probs.values())>1,
                    input_tokens=result.usage.input_tokens, output_tokens=result.usage.output_tokens,
                    returned_model=result.model, response=result.model_dump(mode='json'))
    model = ChatOpenAI(model=c['model'], api_key=key, temperature=c['temperature'],
                       max_tokens=c['max_output_tokens'], timeout=c['timeout_seconds'], max_retries=0)
    with tracing_context(enabled=False):
        result = model.with_structured_output(Decision, method='json_schema', strict=True, include_raw=True).invoke(
            [('system', prompts['llm_system']), ('human', canonical(payload))], config={'callbacks': []})
    parsed, raw = result['parsed'], result['raw']
    use = raw.usage_metadata or {}
    base = dict(input_tokens=use.get('input_tokens'), output_tokens=use.get('output_tokens'),
                returned_model=raw.response_metadata.get('model_name'), response=raw.content)
    if parsed is None or not math.isfinite(parsed.confidence) or not 0<=parsed.confidence<=1:
        return base | dict(error='malformed_or_refused')
    return base | dict(predicted_priority=parsed.priority, criterion=parsed.criterion, confidence=parsed.confidence,
                       rationale=parsed.rationale, missing_information=parsed.missing_information,
                       model_review_reason=parsed.review_reason)


def predict(provider, cid, payload, config, prompts, key):
    start = time.perf_counter()
    attempts = []
    for i in range(3):
        try:
            raw = model_call(provider,payload,config,prompts,key)
            attempts.append(raw.get('error'))
            break
        except Exception as exc:
            status = getattr(exc,'status',None) or getattr(exc,'status_code',None)
            error = f'{type(exc).__name__}:{status}' if status else type(exc).__name__
            attempts.append(error)
            raw = {'error':error,'http_status':status}
            if status not in (429,503) or i == 2:
                break
            time.sleep(2**(i+1))
    return dict(case_id=cid, evaluated_at=now(), latency_ms=(time.perf_counter()-start)*1000,
                attempts=attempts, payload_sha256=hashlib.sha256(canonical(payload).encode()).hexdigest(),
                estimated_cost_usd=estimated_cost(provider,raw), **raw,
                **route(raw,payload['extracted_facts'],config[provider]['confidence_threshold']))


def prepare():
    config,prompts = frozen_inputs()
    catalog = read_json(FROZEN/'maryland_magi_rules.json')
    source = rows(RELEASE/'narratives.jsonl')
    assert len(source)==300 and len({r['case_id'] for r in source})==300
    payloads, timings = {}, {}
    for record in source:
        start = time.perf_counter()
        cid = record['case_id']
        payloads[cid] = evidence(record['narrative'], record['assessment_date'], catalog)
        timings[cid] = (time.perf_counter()-start)*1000
    return config,prompts,payloads,timings


def run(offline=False):
    OUT.mkdir(parents=True, exist_ok=True)
    config,prompts,payloads,timings = prepare()
    refs = {r['case_id']:r for r in rows(RELEASE/'annotations.jsonl')}
    split = partitions(refs)
    artifacts = OUT/'model_configurations'
    artifacts.mkdir(exist_ok=True)
    spec = dict(config=config,prompts=prompts, jev_criteria=CRITERIA, review_reasons=REVIEW, llm_schema=Decision.model_json_schema(),
                iterations=['One development candidate specified from Stage 3A findings before model calls'],
                dataset_sha256=digest(RELEASE/'manifest.json'), policy_catalog_version='0.1.0', rubric_version='0.2.0',
                policy_sha256=digest(FROZEN/'maryland_magi_rules.json'), rubric_sha256=digest(FROZEN/'rubric.md'),
                script_sha256=digest(Path(__file__)), pipeline_sha256=digest(ROOT/'benchmark/stage3b_pipeline.py'),
                split_seed=2026112301, rates=RATES,
                payload_sha256={cid:hashlib.sha256(canonical(p).encode()).hexdigest() for cid,p in payloads.items()})
    manifest_path = OUT/'frozen_manifest.json'
    if manifest_path.exists() and read_json(manifest_path)!=json.loads(canonical(spec)):
        raise ValueError('Resume configuration differs')
    for name,prompt in prompts.items():
        (artifacts/f'{name}.txt').write_text(prompt, encoding='utf-8')
    write_json(artifacts/'providers.json',dict(config=config,review_reasons=REVIEW,jev_criteria=CRITERIA,llm_schema=spec['llm_schema']))
    write_json(OUT/'split.json',split)
    write_json(manifest_path,spec)
    if offline:
        return
    keys = {'jev': PrioritySettings().api_key.get_secret_value(), 'llm': Settings().openai_api_key.get_secret_value()}
    if not all(keys.values()):
        raise ValueError('Missing configured provider credentials')
    def run_provider(provider):
        path = OUT/f'raw_{provider}.jsonl'
        prior = rows(path) if path.exists() else []
        done = {r['case_id'] for r in prior}
        if len(done)!=len(prior) or any(r['payload_sha256']!=spec['payload_sha256'][r['case_id']] for r in prior):
            raise ValueError('Invalid provider checkpoint')
        pending = sorted(payloads.keys()-done, key=lambda cid:(split[cid]!='development',cid))
        def work(cid):
            return predict(provider,cid,payloads[cid],config,prompts,keys[provider])
        with path.open('a',encoding='utf-8') as file:
            if not done and pending:
                first = work(pending.pop(0))
                append(file,first)
                print(provider,'connectivity',first.get('error','ok'),flush=True)
                if first.get('http_status') in (401,403,404):
                    return
                done.add(first['case_id'])
            with ThreadPoolExecutor(max_workers=3) as pool:
                for n,future in enumerate(as_completed([pool.submit(work,cid) for cid in pending]),len(done)+1):
                    append(file,future.result())
                    if n % 50 == 0:
                        print(provider,n,flush=True)
    with (OUT/'.run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start=time.perf_counter()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(run_provider,keys))
        with (OUT/'execution_sessions.jsonl').open('a') as f:
            append(f,dict(finished_at=now(),elapsed_seconds=time.perf_counter()-start))
        from benchmark.stage3b_report import report
        report(payloads,timings,refs,split)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    run(parser.parse_args().offline)
