"""General-purpose OpenAI/LangChain baseline using the unchanged priority rubric."""
import json
import math
from datetime import datetime, timezone
from time import perf_counter
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from langchain_openai import ChatOpenAI
from langsmith import tracing_context
from openai import APIConnectionError, APITimeoutError, APIStatusError
from app.core.config import Settings
from app.schemas.priority_prediction import NarrativeInput
from app.services.priority_classifier import rubric_instructions, sha


class BaselineSettings(BaseSettings):
    model_config=SettingsConfigDict(env_prefix='BENCHMARK_LLM_',env_file='.env',extra='ignore')
    confidence_threshold: float=Field(default=.85,ge=0,le=1,allow_inf_nan=False)
    max_output_tokens: int=Field(default=256,ge=64,le=2048)
    input_usd_per_million: float|None=Field(default=None,ge=0,allow_inf_nan=False)
    output_usd_per_million: float|None=Field(default=None,ge=0,allow_inf_nan=False)


class BaselineDecision(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    priority: Literal['P1_URGENT','P2_PRIORITY','P3_ROUTINE']
    human_review_required: bool
    confidence: float  # Self-reported, never calibrated probabilities.


class LLMPriorityClassifier:
    def __init__(self,settings=None,baseline_settings=None,*,model_factory=ChatOpenAI):
        self.settings=settings if settings is not None else Settings()
        self.baseline_settings=baseline_settings if baseline_settings is not None else BaselineSettings()
        self.model_factory=model_factory
        self.instructions,self.rubric_hash=rubric_instructions()
        self.system_instructions=self.instructions+'\nReturn priority and the independent rubric human-review flag. Also return a self-assessed confidence between 0 and 1; it is not a calibrated probability. No explanations or eligibility decision.'

    def classify(self,request:NarrativeInput):
        start=perf_counter();s=self.baseline_settings
        out=dict(status='error',predicted_priority=None,accepted_priority=None,confidence=None,
            confidence_type='llm_self_reported_uncalibrated',probabilities=None,abstained=True,
            human_review_required=True,human_review_reasons=[],confidence_threshold=s.confidence_threshold,
            threshold_validated=False,latency_ms=0,input_tokens=None,output_tokens=None,
            api_cost_usd=None,estimated_cost_usd=None,cost_basis='No account price or usage available.',
            requested_model=self.settings.openai_model,returned_model=None,rubric_sha256=self.rubric_hash,
            instructions_sha256=sha(self.system_instructions),narrative_sha256=sha(request.narrative),
            assessment_date=request.assessment_date.isoformat(),evaluated_at=datetime.now(timezone.utc).isoformat(),error_code=None)
        def fail(code):
            out.update(error_code=code,human_review_reasons=[code],latency_ms=(perf_counter()-start)*1000)
            return out
        if not self.settings.openai_api_key.get_secret_value().strip():return fail('missing_credentials')
        try:
            model=self.model_factory(model=self.settings.openai_model,api_key=self.settings.openai_api_key.get_secret_value(),
                temperature=0,max_tokens=s.max_output_tokens,timeout=self.settings.ai_timeout_seconds,max_retries=0)
            with tracing_context(enabled=False):
                result=model.with_structured_output(BaselineDecision,method='json_schema',strict=True,include_raw=True).invoke([
                ('system',self.system_instructions),('human',json.dumps({'narrative':request.narrative,'assessment_date':request.assessment_date.isoformat()}))],
                config={'callbacks':[]})
            raw=result['raw'];usage=raw.usage_metadata or {}
            out.update(input_tokens=usage.get('input_tokens'),output_tokens=usage.get('output_tokens'),returned_model=raw.response_metadata.get('model_name'))
            for value in [out['input_tokens'],out['output_tokens']]:
                if value is not None and (type(value)!=int or value<0):return fail('malformed_usage')
            if out['input_tokens'] is not None and out['output_tokens'] is not None and s.input_usd_per_million is not None and s.output_usd_per_million is not None:
                out['estimated_cost_usd']=(out['input_tokens']*s.input_usd_per_million+out['output_tokens']*s.output_usd_per_million)/1e6
                out['cost_basis']='Reported usage times configured rates; no cache discount; not billed cost.'
            if result.get('parsing_error') or result.get('parsed') is None:return fail('malformed_or_refused_response')
            parsed=result['parsed'];d=BaselineDecision.model_validate(parsed.model_dump() if isinstance(parsed,BaseModel) else parsed)
            if not math.isfinite(d.confidence) or not 0<=d.confidence<=1:return fail('malformed_confidence')
            abstain=d.confidence<s.confidence_threshold
            reasons=(['below_experimental_self_report_threshold'] if abstain else [])+(['rubric_special_review_predicted'] if d.human_review_required else [])
            out.update(status='abstained' if abstain else 'predicted',predicted_priority=d.priority,
                accepted_priority=None if reasons else d.priority,confidence=d.confidence,abstained=abstain,
                human_review_required=bool(reasons),human_review_reasons=reasons,latency_ms=(perf_counter()-start)*1000)
            return out
        except APITimeoutError:return fail('timeout')
        except APIConnectionError:return fail('connection_failure')
        except APIStatusError as e:return fail('authentication_failed' if e.status_code in {401,403} else 'rate_limited' if e.status_code==429 else 'api_failure')
        except (ValueError,ValidationError,KeyError,TypeError,AttributeError):return fail('malformed_response')
        except Exception:return fail('unexpected_provider_failure')
