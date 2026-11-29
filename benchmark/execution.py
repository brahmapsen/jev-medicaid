"""Cost quotation and approval gates; never modifies either classifier's rubric."""
import hashlib
import json
import math
from pathlib import Path
from app.services.priority_classifier import PriorityClassifier, PrioritySettings, ROOT
from app.services.llm_priority_classifier import LLMPriorityClassifier
from benchmark.data import sha_file, verify_freeze

SOURCES={'jev':'https://docs.typesafe.ai/models','llm':'https://developers.openai.com/api/docs/models/gpt-4o-mini'}


def canonical_hash(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def estimate_cost(split,texts,jev=None,llm=None):
    jev=jev or PriorityClassifier();llm=llm or LLMPriorityClassifier()
    verify_freeze(split)
    jm=jev.settings.model;lm=llm.settings.openai_model
    if jm!='jev-1.14.0' or lm not in {'gpt-4o-mini','gpt-4o-mini-2024-07-18'}:
        raise ValueError('No verified quote for configured model; research and add its actual pricing before approval.')
    rates={'jev':dict(input_usd_per_million=.042,output_usd_per_million=0.),
           'llm':dict(input_usd_per_million=.15,output_usd_per_million=.60)}
    ids=split['test_ids'];n=len(ids)
    # No tokenizer model downloads or provider calls. Include framing/schema allowance.
    jbytes=[len((jev.instructions*2+texts[i]).encode())+2048 for i in ids]
    lbytes=[len((llm.system_instructions+texts[i]).encode())+2048 for i in ids]
    maxout=llm.baseline_settings.max_output_tokens
    planning=sum(jbytes)/4*.042/1e6+sum(lbytes)/4*.15/1e6+n*maxout*.60/1e6
    # One UTF-8 byte per token plus framing is conservative for this text, not an API billing bound.
    allowance=(sum(jbytes)*.042/1e6+sum(lbytes)*.15/1e6+n*maxout*.60/1e6)*1.5
    quoted=dict(purpose='Paired held-out inference only; not all 200 cases',case_count=n,requests=2*n,
        test_ids=ids,split_sha256=canonical_hash(split),rates=rates,pricing_sources=SOURCES,pricing_checked_on='2026-11-15',
        models={'jev':jm,'llm':lm},llm_model_deprecated_per_current_official_page=True,
        thresholds={'jev':jev.settings.confidence_threshold,'llm':llm.baseline_settings.confidence_threshold},
        input_character_bytes={'jev_total_with_framing':sum(jbytes),'llm_total_with_framing':sum(lbytes)},
        llm_max_output_tokens=maxout,planning_estimated_total_usd=planning,approval_allowance_usd=allowance,
        maximum_case_allowance_usd=1.5*(max(jbytes)*.042+max(lbytes)*.15+maxout*.60)/1e6,
        token_assumptions='Planning input = UTF-8 bytes/4; output=max configured LLM tokens. Allowance=input UTF-8 bytes as tokens plus framing and 50% margin. No cached-token discount.',
        account_billing_verified=False,billing_guarantee=False,automatic_retries=0,
        code_sha256={name:sha_file(ROOT/name) for name in ['app/services/priority_classifier.py','app/services/llm_priority_classifier.py','benchmark/execution.py','benchmark/metrics.py','benchmark/report.py','scripts/evaluate_priority.py','benchmark/data.py']},
        inputs_sent=['narrative','assessment_date'],rubric_sha256=jev.rubric_hash,
        jev_instructions_sha256=hashlib.sha256(jev.instructions.encode()).hexdigest(),
        llm_instructions_sha256=hashlib.sha256(llm.system_instructions.encode()).hexdigest())
    quoted['approval_sha256']=canonical_hash(quoted)
    return quoted


def approve_full_run(quote,split,texts,approved_hash,budget,jev,llm):
    if not approved_hash or approved_hash!=quote['approval_sha256']:
        raise ValueError('Explicit approval of this estimate hash is required')
    if budget is None or not math.isfinite(budget) or budget<quote['approval_allowance_usd']:
        raise ValueError('Approved budget must cover the quoted planning allowance')
    fresh=estimate_cost(split,texts,jev,llm)
    if fresh!=quote:raise ValueError('Frozen estimate no longer matches data, model, prompt, thresholds or code')
    if not jev.settings.api_key.get_secret_value().strip() or not llm.settings.openai_api_key.get_secret_value().strip():
        raise ValueError('Both private provider credentials are required')
    return True
