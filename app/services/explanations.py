"""LLM-selected citations, rendered from stored facts with no free-form factual claims."""
from datetime import datetime, timezone
import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from app.core.config import Settings
from app.schemas.base import APIModel


class ExplanationPlan(APIModel):
    rule_ids: list[str]
    fact_keys: list[str]


class GroundedExplainer:
    def __init__(self,settings: Settings,*,model_factory=ChatOpenAI):
        self.settings=settings
        self.model_factory=model_factory

    def generate(self,assessment):
        matched=[r for r in assessment.rule_results if r.status=='matched']
        metadata={'status':'not_evaluated','modelId':None,'evaluatedAt':datetime.now(timezone.utc).isoformat()}
        if self.settings.openai_mode=='disabled' or not matched:
            return assessment.explanation,'deterministic',{**metadata,'reason':'Explanation model disabled or no matched rules.'}
        if self.settings.openai_mode=='live' and not self.settings.openai_api_key.get_secret_value():
            return assessment.explanation,'deterministic',{**metadata,'reason':'OPENAI_API_KEY is not configured.'}
        evidence={r.rule_id:r.relevant_facts for r in matched}
        try:
            if self.settings.openai_mode=='deterministic_mock':
                plan=ExplanationPlan(rule_ids=list(evidence),fact_keys=sorted({k for facts in evidence.values() for k in facts}))
            else:
                model=self.model_factory(model=self.settings.openai_model,api_key=self.settings.openai_api_key.get_secret_value(),timeout=self.settings.ai_timeout_seconds,max_retries=0)
                prompt=ChatPromptTemplate.from_messages([
                    ('system','Select the most relevant rule IDs and fact keys for a plain-language explanation. Use only the supplied deterministic matches. Do not generate facts, decisions, probabilities or prose.'),
                    ('human','Verified matches and facts: {evidence}')])
                raw=(prompt | model.with_structured_output(ExplanationPlan,method='json_schema',strict=True)).invoke({'evidence':json.dumps(evidence)})
                plan=raw if isinstance(raw,ExplanationPlan) else ExplanationPlan.model_validate(raw)
            if not plan.rule_ids or len(plan.rule_ids)!=len(set(plan.rule_ids)) or not set(plan.rule_ids)<=set(evidence):
                raise ValueError('Ungrounded rule citation')
            allowed={k for rid in plan.rule_ids for k in evidence[rid]}
            if not plan.fact_keys or not set(plan.fact_keys)<=allowed:
                raise ValueError('Ungrounded fact citation')
            # The model chooses ordering/citations; all wording and values below come from actual matches.
            labels={'renewalDueDate':'Renewal deadline','renewalComplete':'Renewal completion recorded','missingDocumentCount':'Missing documents','pendingFollowUpCount':'Pending follow-ups','incomeChanged':'Reported income changed','householdChanged':'Household changed','conflictingInformation':'Conflicting information','noOutreachResponse':'Outreach unanswered beyond the configured interval'}
            def display(value):
                if value is None: return 'unknown'
                if type(value) is bool: return 'yes' if value else 'no'
                return str(value)
            sentences=[]
            for rid in plan.rule_ids:
                result=next(r for r in matched if r.rule_id==rid)
                facts=', '.join(f'{labels.get(key,key)}: {display(value)}' for key,value in result.relevant_facts.items() if key in plan.fact_keys)
                if not facts: raise ValueError('Rule has no cited evidence')
                sentences.append(f'{result.rule_name or result.resulting_flag}: {facts}. Suggested follow-up: {result.recommended_action} [{rid}, version {result.version}]')
            sentences.append('These illustrative workflow flags support human review; they do not determine eligibility.')
            status='deterministic_mock' if self.settings.openai_mode=='deterministic_mock' else 'evaluated'
            source='deterministic' if status=='deterministic_mock' else 'openai_grounded_template'
            return ' '.join(sentences),source,{**metadata,'status':status,'modelId':'explanation-plan-fixture-v1' if status=='deterministic_mock' else self.settings.openai_model,'citations':plan.model_dump(by_alias=True),'reason':'Model-selected citations; text rendered exclusively from verified rule results.'}
        except Exception as exc:
            return assessment.explanation,'deterministic',{**metadata,'status':'failed','reason':f'Grounding or explanation generation failed ({type(exc).__name__}); deterministic explanation retained.'}
