"""Offline mock report, a two-case live development smoke, or cost-approved paired test inference."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from app.services.priority_classifier import PriorityClassifier,ROOT,LABELS
from app.services.llm_priority_classifier import LLMPriorityClassifier
from app.schemas.priority_prediction import NarrativeInput
from benchmark.data import load_dataset,verify_freeze
from benchmark.execution import estimate_cost,approve_full_run
from benchmark.report import write_reports


def mock_prediction(name,request):
    # Intentional artificial fixture choices, solely a function of permitted model input.
    h=int(hashlib.sha256((name+request.narrative).encode()).hexdigest()[:8],16)
    label=LABELS[h%3];low=h%4==0;conf=.4 if low else .95;review=low or h%5==0
    return dict(status='abstained' if low else 'predicted',predicted_priority=label,
        accepted_priority=None if review else label,confidence=conf,probabilities=None,
        confidence_type='fabricated_fixture',confidence_threshold=.85,abstained=low,
        human_review_required=review,human_review_reasons=['mock_review'] if review else [],
        latency_ms=10.+h%10,input_tokens=100,output_tokens=10,api_cost_usd=None,
        estimated_cost_usd=None,requested_model='MOCK_FIXTURE_NOT_PROVIDER',returned_model='MOCK_FIXTURE_NOT_PROVIDER',
        error_code=None,narrative_sha256=hashlib.sha256(request.narrative.encode()).hexdigest(),
        assessment_date=request.assessment_date.isoformat())


def execute(mode,prepared,output,*,approved_hash=None,budget=None,jev=None,llm=None):
    prepared=Path(prepared).resolve();output=Path(output).resolve()
    if output.is_relative_to(ROOT/'datasets'):raise ValueError('Do not write inside dataset release')
    split=json.loads((prepared/'splits.json').read_text());audit=json.loads((prepared/'data_audit.json').read_text())
    verify_freeze(split);texts,refs=load_dataset()
    jev=jev or PriorityClassifier();llm=llm or LLMPriorityClassifier()
    quote_path=prepared/'cost_estimate.json'
    if mode=='estimate':
        quote=estimate_cost(split,texts,jev,llm)
        if quote_path.exists():raise ValueError('Quote exists; use a new prepared directory rather than overwrite an approval artifact')
        quote_path.write_text(json.dumps(quote,indent=2,sort_keys=True)+'\n')
        return quote
    quote=json.loads(quote_path.read_text())
    if mode not in {'mock','smoke','live'}:raise ValueError('Unknown mode')
    if mode=='live':approve_full_run(quote,split,texts,approved_hash,budget,jev,llm)
    if mode=='smoke':
        if not jev.settings.api_key.get_secret_value().strip() or not llm.settings.openai_api_key.get_secret_value().strip():
            raise ValueError('Both provider credentials are required for the small live smoke')
        # Already-exposed development IDs only: no held-out data is consumed by smoke.
        ids=sorted(set(split['known_live_exposed_ids'])&set(split['development_ids']))[:2]
        if len(ids)!=2:raise ValueError('No two already-exposed development IDs available for smoke')
    else:ids=split['test_ids']
    if (output/'metrics.json').exists() or (output/'jev_predictions.jsonl').exists():
        raise ValueError('Use a fresh output directory; existing results are never overwritten')
    output.mkdir(parents=True,exist_ok=True)
    for name,payload in [('splits.json',split),('data_audit.json',audit),('cost_estimate.json',quote)]:
        target=output/name
        if not target.exists():target.write_text(json.dumps(payload,indent=2,sort_keys=True)+'\n')
    (output/'execution_manifest.json').write_text(json.dumps(dict(mode=mode,case_ids=ids,
        estimate_sha256=quote['approval_sha256'],approved_budget_usd=budget,
        split_sha256=quote['split_sha256'],labels_sent_to_models=False,
        held_out_paid_calls_in_this_run=mode=='live',rubric_sha256=jev.rubric_hash,
        llm_instructions=llm.system_instructions,jev_instructions=jev.instructions),indent=2)+'\n')
    results={'jev':[],'llm':[]};spent=0.;stop=False
    files={name:(output/f'{name}_predictions.jsonl').open('x') for name in results}
    try:
        for cid in ids:
            if mode=='live' and spent+quote['maximum_case_allowance_usd']>budget:break
            request=NarrativeInput(narrative=texts[cid],assessment_date=date(2026,11,15))
            for name,classifier in [('jev',jev),('llm',llm)]:
                if mode=='mock':r=mock_prediction(name,request)
                else:
                    raw=classifier.classify(request)
                    r=raw.model_dump(mode='json') if hasattr(raw,'model_dump') else raw
                if r['narrative_sha256']!=hashlib.sha256(texts[cid].encode()).hexdigest():raise ValueError('Prediction input hash mismatch')
                row={'case_id':cid,**r,'execution_mode':mode}
                results[name].append(row);files[name].write(json.dumps(row,allow_nan=False)+'\n');files[name].flush()
                if mode!='mock':
                    rate=quote['rates'][name];it,ot=r['input_tokens'],r['output_tokens']
                    if it is not None and ot is not None:spent+=(it*rate['input_usd_per_million']+ot*rate['output_usd_per_million'])/1e6
                    elif mode=='live':stop=True # Unknown billing: no further paid cases.
                    if r.get('error_code') in {'authentication_failed','rate_limited'}:stop=True
                if stop:break
            if stop:break
    finally:
        for f in files.values():f.close()
    metrics=write_reports(output,ids,texts,refs,results['jev'],results['llm'],mode=mode,split=split,audit=audit,estimate=quote)
    return dict(mode=mode,selected_count=len(ids),jev_attempted=len(results['jev']),llm_attempted=len(results['llm']),estimated_known_spend_usd=spent,real_benchmark_status=metrics['real_benchmark_status'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['estimate','mock','smoke','live'],default='mock')
    p.add_argument('--prepared',type=Path,default=ROOT/'evaluation')
    p.add_argument('--output',type=Path,default=ROOT/'evaluation')
    p.add_argument('--approved-estimate-sha256')
    p.add_argument('--approved-budget-usd',type=float)
    a=p.parse_args()
    try:
        result=execute(a.mode,a.prepared,a.output,approved_hash=a.approved_estimate_sha256,budget=a.approved_budget_usd)
    except (ValueError,OSError,KeyError):p.exit(2,'Evaluation preflight failed: verify prepared/frozen files, model pricing, fresh output, credentials and explicit cost approval.\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
