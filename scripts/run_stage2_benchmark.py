"""Run the explicitly authorized Stage 2 policy-informed comparison."""
import argparse
import fcntl
import hashlib
import json
import math
import os
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from langchain_openai import ChatOpenAI
from langsmith import tracing_context
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import Field
from typesafe_sdk import Choice, RetryPolicy, TypeSafeAPIError, TypeSafeClient

from app.core.config import Settings
from app.services.llm_priority_classifier import BaselineDecision
from app.services.priority_classifier import LABELS, REVIEW_LABELS, PrioritySettings, validate_choice
from benchmark.stage1d.policy import policy_findings
from scripts.generate_stage1e_benchmark import RELEASE, digest, read_json, rows, verify, write_json

ROOT = RELEASE.parents[2]
OUTPUT = ROOT / 'benchmark/stage2/v1.0.0'
RATES = {'jev': (0.042, 0), 'llm': (0.15, 0.60)}
PRICE_SOURCES = {'jev': 'https://docs.typesafe.ai/models',
                 'llm': 'https://developers.openai.com/api/docs/models/gpt-4o-mini'}
REASONS = {
    'deadline': 'An operative deadline is the main basis for prioritizing the unfinished task.',
    'coverage_gap': 'An addressable current coverage gap is the main basis.',
    'access': 'A coverage-related medication or care access barrier is the main basis.',
    'uncertainty': 'Material uncertainty affecting current processing is the main basis.',
    'completion_barrier': 'A current barrier prevents completion of a specific task.',
    'record_change': 'Required change reporting or correction remains unfinished.',
    'ordinary_work': 'Ordinary pending work has no supported urgent or priority trigger.',
    'insufficient_evidence': 'The case evidence does not support a clear leading rationale.',
}


class DecisionWithRationale(BaselineDecision):
    rationale: str = Field(description='One short sentence citing the documented case fact that most supports the priority.')


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def load():
    verify(RELEASE)
    frozen = RELEASE / 'frozen'
    catalog = read_json(frozen / 'maryland_magi_rules.json')
    config = read_json(frozen / 'arm-b.json')
    rules = {r['rule_id']: r for r in catalog['rules']}
    cases = rows(RELEASE / 'cases.jsonl')
    refs = {r['case_id']: r for r in rows(RELEASE / 'annotations.jsonl')}
    assert len(cases) == len(refs) == 300
    assert Counter(r['provisional_priority'] for r in refs.values()) == dict.fromkeys(LABELS, 100)
    evidence = {}
    for case in cases:
        selected = []
        for finding in policy_findings(case, catalog):
            rule = rules[finding['rule_id']]
            # Include catalog text only for supported temporal scope, or an
            # unresolved interpretation in the contemporaneous historical snapshot.
            item = {k: finding[k] for k in ('rule_id', 'version', 'status', 'effective_date', 'sources')}
            if finding['status'] in {'historical_reference', 'dated_policy_in_scope', 'federal_scope_confirmed'}:
                item.update(summary=rule['summary'], limitations=rule['limitations'])
            elif finding['status'] == 'policy_interpretation_unresolved':
                item.update(summary=rule['summary'], limitations=rule['limitations'])
            selected.append(item)
        evidence[case['case_id']] = {k: case[k] for k in ('narrative', 'assessment_date')} | {'policy_findings': selected}
    prompts = {name: (frozen / f'arm-b-{name}.txt').read_bytes().decode('utf-8')
               for name in ('jev_priority', 'jev_review', 'llm_system')}
    prompts['jev_rationale'] = ('From this same case evidence, select the documented factor that best explains '
                                'the administrative priority under the rubric. ' + prompts['jev_priority'])
    prompts['llm_system'] = prompts['llm_system'].replace('Return no explanation or eligibility decision.',
        'Return a brief classification rationale grounded in the supplied facts. Do not return an eligibility decision.')
    return evidence, refs, config, prompts


def request_jev(key, options, prompts, data, started):
    with TypeSafeClient(api_key=key, model=options['model'], timeout=options['timeout_seconds'],
                        retry=RetryPolicy(max_retries=0)) as client:
        response = client.system_one(state=data, questions={
            'priority': Choice(instructions=prompts['jev_priority'], criteria=options['priority_criteria']),
            'review': Choice(instructions=prompts['jev_review'], criteria=options['review_criteria']),
            'rationale': Choice(instructions=prompts['jev_rationale'], criteria=REASONS),
        })
    received = response.model_dump(mode='json')
    label, confidence, probabilities = validate_choice(response.choices['priority'], LABELS)
    review, review_conf, _ = validate_choice(response.choices['review'], REVIEW_LABELS)
    reason, _, _ = validate_choice(response.choices['rationale'], tuple(REASONS))
    tie = sum(math.isclose(p, probabilities[label], abs_tol=1e-9) for p in probabilities.values()) > 1
    threshold = options['confidence_threshold']
    flags = [flag for flag, active in (
        ('below_threshold', confidence < threshold), ('tied_priority_probabilities', tie),
        ('rubric_special_review_predicted', review == 'review_required'), ('uncertain_review_prediction', review_conf < threshold),
    ) if active]
    return dict(predicted_priority=label, confidence=confidence, probabilities=probabilities, review_confidence=review_conf,
                rationale=REASONS[reason], rationale_kind='jev_selected_evidence_category', human_review_reasons=flags,
                abstained=confidence < threshold or tie, returned_model=response.model,
                input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens,
                request_latency_ms=(time.perf_counter()-started)*1000, response=received)


def request_llm(key, options, prompts, data, started):
    model = ChatOpenAI(model=options['model'], api_key=key, temperature=options['temperature'],
                       max_tokens=options['max_output_tokens'], timeout=options['timeout_seconds'], max_retries=0)
    with tracing_context(enabled=False):
        result = model.with_structured_output(DecisionWithRationale, method='json_schema', strict=True,
            include_raw=True).invoke([('system', prompts['llm_system']), ('human', canonical(data))], config={'callbacks': []})
    raw, parsed = result['raw'], result['parsed']
    usage = raw.usage_metadata or {}
    response = dict(content=raw.content, finish_reason=raw.response_metadata.get('finish_reason'),
                    request_id=raw.id, usage=usage)
    base = dict(input_tokens=usage.get('input_tokens'), output_tokens=usage.get('output_tokens'),
                returned_model=raw.response_metadata.get('model_name'), response=response,
                request_latency_ms=(time.perf_counter()-started)*1000)
    if parsed is None or not math.isfinite(parsed.confidence) or not 0 <= parsed.confidence <= 1:
        return base | {'error_code': 'malformed_or_refused_response'}
    low = parsed.confidence < options['confidence_threshold']
    flags = (['below_threshold'] if low else []) + (['rubric_special_review_predicted'] if parsed.human_review_required else [])
    return base | dict(predicted_priority=parsed.priority, confidence=parsed.confidence, rationale=parsed.rationale,
                       rationale_kind='llm_generated', human_review_reasons=flags, abstained=low)


def estimated_cost(provider, result):
    tin, tout = result.get('input_tokens'), result.get('output_tokens')
    in_rate, out_rate = RATES[provider]
    if type(tin) is not int or tin < 0 or (out_rate and (type(tout) is not int or tout < 0)):
        return None
    return (tin * in_rate + (tout or 0) * out_rate) / 1_000_000


def classify(provider, key, config, prompts, cid, data):
    start = time.perf_counter()
    options = config[provider]
    request = request_jev if provider == 'jev' else request_llm
    attempts = []
    for attempt in range(3):
        began = time.perf_counter()
        try:
            result = request(key, options, prompts, data, began)
        except (TypeSafeAPIError, APIStatusError) as exc:
            status = getattr(exc, 'status', None) or getattr(exc, 'status_code', None)
            result = dict(http_status=status, error_code='rate_limited' if status == 429 else
                          'provider_unavailable' if status == 503 else 'provider_http_error')
        except (APITimeoutError, APIConnectionError) as exc:
            status = None
            result = dict(error_code=type(exc).__name__)
        except Exception as exc:
            status = None
            result = dict(error_code=type(exc).__name__)
        else:
            status = None
        attempts.append(dict(attempt=attempt+1, http_status=status, error_code=result.get('error_code'),
                             latency_ms=(time.perf_counter()-began)*1000))
        if status not in (429, 503) or attempt == 2:
            break
        time.sleep(2 ** (attempt + 1))
    error = result.get('error_code')
    flags = [error] if error else result['human_review_reasons']
    return result | dict(case_id=cid, requested_model=options['model'], attempts=attempts,
        retry_count=len(attempts)-1, evaluated_at=now(), latency_ms=(time.perf_counter()-start)*1000,
        status='error' if error else 'abstained' if result['abstained'] else 'predicted',
        accepted_priority=None if flags else result['predicted_priority'], human_review_required=bool(flags),
        human_review_reasons=flags, abstained=True if error else result['abstained'],
        confidence_threshold=options['confidence_threshold'], estimated_cost_usd=estimated_cost(provider, result),
        input_sha256=hashlib.sha256(canonical(data).encode()).hexdigest())


def append(file, value):
    file.write(canonical(value) + '\n')
    file.flush()
    os.fsync(file.fileno())


def run(output):
    evidence, refs, config, prompts = load()
    keys = {'jev': PrioritySettings().api_key.get_secret_value(), 'llm': Settings().openai_api_key.get_secret_value()}
    if any(not key.strip() for key in keys.values()):
        raise ValueError('Provider credentials missing')
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = dict(dataset_manifest_sha256=digest(RELEASE/'manifest.json'), config=config, prompts=prompts,
            input_sha256={cid: hashlib.sha256(canonical(item).encode()).hexdigest() for cid, item in evidence.items()},
            jev_rationale_criteria=REASONS, llm_schema=DecisionWithRationale.model_json_schema(),
            prices_per_million=RATES, price_sources=PRICE_SOURCES, workers_per_provider=3,
            max_attempts=3, retry_statuses=[429,503], retry_wait_seconds=[2,4], runner_sha256=digest(Path(__file__)))
        manifest_path = output/'request_manifest.json'
        if manifest_path.exists():
            if read_json(manifest_path) != json.loads(canonical(manifest)):
                raise ValueError('Resume configuration differs from the original run')
        else:
            write_json(manifest_path, manifest)

        began = now()
        start = time.perf_counter()

        def provider_run(provider):
            path = output / f'raw_{provider}.jsonl'
            previous = rows(path) if path.exists() else []
            done = {r['case_id'] for r in previous}
            if len(done) != len(previous) or not done <= evidence.keys():
                raise ValueError('Invalid checkpoint IDs')
            for record in previous:
                if record['input_sha256'] != manifest['input_sha256'][record['case_id']]:
                    raise ValueError('Checkpoint input hash mismatch')
            pending = [cid for cid in evidence if cid not in done]
            with path.open('a', encoding='utf-8') as file:
                def work(cid):
                    return classify(provider, keys[provider], config, prompts, cid, evidence[cid])
                if not previous and pending:
                    result = work(pending.pop(0))
                    append(file, result)
                    done.add(result['case_id'])
                    print(f'{provider}: first case {result["status"]}, {result.get("error_code")}, {result.get("http_status")}', flush=True)
                    if result.get('http_status') in (401, 403, 404):
                        return dict(blocked=result['http_status'], completed=len(done))
                # One worker per lane. Persist each result in completion order.
                completed = len(done)
                from concurrent.futures import as_completed
                with ThreadPoolExecutor(max_workers=3) as pool:
                    for future in as_completed([pool.submit(work, cid) for cid in pending]):
                        record = future.result()
                        append(file, record)
                        completed += 1
                        if completed % 25 == 0 or completed == 300:
                            print(f'{provider}: checkpointed {completed}/300', flush=True)
                return dict(completed=completed)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {name: pool.submit(provider_run, name) for name in keys}
            states = {name: future.result() for name, future in futures.items()}
        with (output/'execution_sessions.jsonl').open('a', encoding='utf-8') as file:
            append(file, dict(started_at=began, finished_at=now(), elapsed_seconds=time.perf_counter()-start, states=states))
        verify(RELEASE)
        from benchmark.stage2_report import report
        report(output, refs, config, manifest, RELEASE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(RELEASE.parent):
        parser.error('Use an output outside the Stage 1E dataset tree')
    run(args.output)


if __name__ == '__main__':
    main()
