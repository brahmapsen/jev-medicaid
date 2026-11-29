import copy
import json
import math
from datetime import date
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage
from app.core.config import Settings
from app.schemas.priority_prediction import NarrativeInput
from app.services.llm_priority_classifier import LLMPriorityClassifier,BaselineSettings
from app.services.priority_classifier import ROOT,LABELS
from benchmark.data import prepare,load_dataset,verify_freeze
from benchmark.metrics import measure,percentile
from benchmark.execution import approve_full_run,estimate_cost
from scripts.evaluate_priority import execute,mock_prediction

REQ=NarrativeInput(narrative='Renewal due 2026-11-20; the requested evidence remains outstanding.',assessment_date=date(2026,11,15))


def baseline(payload=None,*,parsing_error=None,handler=None):
    seen=[]
    class Fake:
        def __init__(self,**kw):seen.append(('config',kw))
        def with_structured_output(self,schema,**kw):
            seen.append(('schema',kw));return self
        def invoke(self,messages,config=None):
            seen.append(('messages',messages))
            if handler:raise handler
            return {'raw':AIMessage(content='',usage_metadata={'input_tokens':100,'output_tokens':10,'total_tokens':110},response_metadata={'model_name':'mock-llm'}),
                'parsed':payload if payload is not None else {'priority':'P1_URGENT','human_review_required':False,'confidence':.95},'parsing_error':parsing_error}
    return LLMPriorityClassifier(Settings(_env_file=None,openai_api_key='unit-secret'),BaselineSettings(_env_file=None,input_usd_per_million=.15,output_usd_per_million=.6),model_factory=Fake),seen


def test_baseline_same_rubric_allowlisted_context_and_usage():
    model,seen=baseline();r=model.classify(REQ)
    assert r['predicted_priority']=='P1_URGENT' and not r['human_review_required']
    assert r['probabilities'] is None and r['confidence_type']=='llm_self_reported_uncalibrated'
    assert r['input_tokens']==100 and r['output_tokens']==10
    assert r['estimated_cost_usd']==pytest.approx(.000021)
    assert seen[0][1]['temperature']==0 and seen[0][1]['max_retries']==0
    state=json.loads(next(v for k,v in seen if k=='messages')[1][1])
    assert state=={'narrative':REQ.narrative,'assessment_date':'2026-11-15'}
    assert 'MD-EX-' not in model.system_instructions


@pytest.mark.parametrize('payload',[
    {'priority':'P4','human_review_required':False,'confidence':.9},
    {'priority':'P1_URGENT','human_review_required':False,'confidence':2.},
    {'priority':'P1_URGENT','human_review_required':False,'confidence':float('nan')},
    {'priority':'P1_URGENT','human_review_required':False},
])
def test_baseline_invalid_output_fails_closed(payload):
    model,_=baseline(payload);r=model.classify(REQ)
    assert r['status']=='error' and r['human_review_required'] and r['predicted_priority'] is None


def test_baseline_low_confidence_and_rubric_review_are_independent():
    for confidence,flag in [(.2,False),(.95,True)]:
        model,_=baseline({'priority':'P1_URGENT','human_review_required':flag,'confidence':confidence})
        r=model.classify(REQ)
        assert r['human_review_required'] and r['accepted_priority'] is None
        assert r['abstained']==(confidence<.85)


def test_baseline_missing_credentials_and_sanitized_error():
    m=LLMPriorityClassifier(Settings(_env_file=None,openai_api_key=''))
    assert m.classify(REQ)['error_code']=='missing_credentials'
    m,_=baseline(handler=RuntimeError('unit-secret raw provider text'))
    assert 'unit-secret' not in json.dumps(m.classify(REQ))


@pytest.fixture(scope='module')
def prepared():return prepare()


def test_split_reproducibility_stratification_and_template_disjointness(prepared):
    split,audit=prepared
    assert prepare()==prepared
    assert len(split['development_ids'])==160 and len(split['test_ids'])==40
    assert split['distributions']['test']=={'P1_URGENT':10,'P2_PRIORITY':20,'P3_ROUTINE':10}
    dev=set(split['development_ids']);test=set(split['test_ids'])
    assert not dev&test and len(dev|test)==200
    for group in set(split['group_by_case'].values()):
        members={c for c,g in split['group_by_case'].items() if g==group}
        assert members<=dev or members<=test
    for pair in audit['near_duplicate_pairs']:
        assert (pair['case_a'] in dev)==(pair['case_b'] in dev)
    assert not audit['exact_duplicate_pairs'] and not audit['identical_text_conflicting_labels']
    assert audit['possible_test_contamination'] and not split['known_live_exposed_ids_in_test']
    verify_freeze(split)


def prediction(cid,label,**kw):
    return dict(case_id=cid,status='predicted',predicted_priority=label,accepted_priority=label,
        confidence=.95,confidence_threshold=.85,human_review_required=False,abstained=False,
        latency_ms=10.,input_tokens=100,output_tokens=10,**kw)


def test_hand_computed_metrics_failures_and_urgent_undertriage():
    refs={str(i):{'provisional_priority':label} for i,label in enumerate(['P1_URGENT','P1_URGENT','P2_PRIORITY','P3_ROUTINE'])}
    rows=[prediction('0','P3_ROUTINE'),prediction('1','P2_PRIORITY'),prediction('2','P2_PRIORITY')]
    m=measure(list(refs),refs,rows,{'input_usd_per_million':.15,'output_usd_per_million':.6})
    assert m['overall_accuracy']==.25
    assert m['per_class']['P2_PRIORITY']['precision']==.5 and m['per_class']['P2_PRIORITY']['recall']==1
    assert m['macro_f1']==pytest.approx((2/3)/3)
    assert m['urgent_case_analysis']['p1_as_p3_count']==1 and m['urgent_case_analysis']['p1_as_p3_percentage_of_p1']==50.
    assert m['urgent_case_analysis']['p1_as_p2_count']==1
    assert m['missing_prediction_count']==1 and m['human_review']['rate']==.25
    assert m['accuracy_on_accepted_predictions']==pytest.approx(1/3)
    assert m['confusion_matrix']['counts'][2][3]==1
    assert m['cost']['estimated_cost_per_1000_attempted_cases_usd']==pytest.approx(.021)


def test_all_abstentions_and_unknown_cost_do_not_become_zero():
    refs={'x':{'provisional_priority':'P1_URGENT'}}
    r=prediction('x','P1_URGENT');r.update(accepted_priority=None,human_review_required=True,abstained=True,status='abstained',confidence=.3,input_tokens=None)
    m=measure(['x'],refs,[r],{'input_usd_per_million':.1,'output_usd_per_million':.1})
    assert m['overall_accuracy']==1 and m['accuracy_on_accepted_predictions'] is None
    assert m['accepted_coverage']==0 and m['high_confidence_coverage']==0
    assert m['cost']['estimated_cost_per_1000_attempted_cases_usd'] is None
    assert percentile([10,20],.95)==19.5


def test_foreign_duplicate_predictions_rejected():
    refs={'x':{'provisional_priority':'P1_URGENT'}}
    with pytest.raises(ValueError):measure(['x'],refs,[prediction('y','P1_URGENT')],None)
    with pytest.raises(ValueError):measure(['x'],refs,[prediction('x','P1_URGENT')]*2,None)


def test_paid_execution_rejected_before_provider_calls(tmp_path,prepared):
    split,audit=prepared
    for name,data in [('splits.json',split),('data_audit.json',audit)]:
        (tmp_path/name).write_text(json.dumps(data))
    texts,_=load_dataset();quote=estimate_cost(split,texts)
    (tmp_path/'cost_estimate.json').write_text(json.dumps(quote))
    with pytest.raises(ValueError,match='approval'):execute('live',tmp_path,tmp_path/'out')


@pytest.mark.parametrize('budget',[None,float('nan'),float('inf'),0.])
def test_invalid_approved_budget_rejected(prepared,budget):
    from app.services.priority_classifier import PriorityClassifier
    split,_=prepared;texts,_=load_dataset();j=PriorityClassifier();l=LLMPriorityClassifier()
    quote=estimate_cost(split,texts,j,l)
    with pytest.raises(ValueError):approve_full_run(quote,split,texts,quote['approval_sha256'],budget,j,l)


def test_full_mock_reports_are_explicit_and_both_models_have_same_ids(tmp_path,prepared):
    split,audit=prepared
    for name,data in [('splits.json',split),('data_audit.json',audit)]:
        (tmp_path/name).write_text(json.dumps(data))
    texts,_=load_dataset();quote=estimate_cost(split,texts)
    (tmp_path/'cost_estimate.json').write_text(json.dumps(quote))
    result=execute('mock',tmp_path,tmp_path/'out')
    assert result['jev_attempted']==result['llm_attempted']==40
    metrics=json.loads((tmp_path/'out/metrics.json').read_text())
    assert metrics['results_are_mock_fixtures'] and metrics['real_benchmark_status']=='NOT_RUN_AWAITING_COST_APPROVAL'
    assert (tmp_path/'out/confusion_matrix.png').read_bytes().startswith(b'\x89PNG')
    assert 'MOCK PIPELINE' in (tmp_path/'out/benchmark_report.md').read_text()
    assert 'policy_rule_references' in (tmp_path/'out/errors.csv').read_text()


def test_mock_predictions_depend_only_on_narrative_and_not_references():
    a=mock_prediction('jev',REQ);b=mock_prediction('jev',REQ)
    assert a==b and a['returned_model']=='MOCK_FIXTURE_NOT_PROVIDER'


def test_baseline_timeout_and_auth_errors_are_sanitized():
    import httpx
    from openai import APITimeoutError,AuthenticationError
    req=httpx.Request('POST','https://api.openai.com/v1/chat/completions')
    for exc,code in [(APITimeoutError(request=req),'timeout'),
                     (AuthenticationError('private provider text',response=httpx.Response(401,request=req),body=None),'authentication_failed')]:
        model,_=baseline(handler=exc)
        result=model.classify(REQ)
        assert result['error_code']==code and 'private provider text' not in json.dumps(result)


def test_baseline_refusal_preserves_reported_usage():
    model,_=baseline(parsing_error=ValueError('refused'))
    r=model.classify(REQ)
    assert r['status']=='error' and r['input_tokens']==100 and r['output_tokens']==10


def test_split_freeze_rejects_tampered_jev_fingerprint(prepared):
    split=copy.deepcopy(prepared[0]);split['frozen_sha256']['app/services/priority_classifier.py']='wrong'
    with pytest.raises(ValueError,match='Jev/rubric'):verify_freeze(split)


def test_reference_labels_never_enter_provider_calls(tmp_path,prepared):
    from app.services.priority_classifier import sha,rubric_instructions
    split,audit=prepared
    for name,data in [('splits.json',split),('data_audit.json',audit)]:
        (tmp_path/name).write_text(json.dumps(data))
    texts,_=load_dataset();quote=estimate_cost(split,texts)
    (tmp_path/'cost_estimate.json').write_text(json.dumps(quote))
    calls=[]
    class Spy:
        def __init__(self,name):
            self.name=name;self.instructions,self.rubric_hash=rubric_instructions()
            self.system_instructions=self.instructions
            from pydantic import SecretStr
            self.settings=SimpleNamespace(api_key=SecretStr('fake'),openai_api_key=SecretStr('fake'))
        def classify(self,request):
            assert set(request.model_dump())=={'narrative','assessment_date'}
            calls.append((self.name,request.narrative))
            return mock_prediction(self.name,request)
    result=execute('smoke',tmp_path,tmp_path/'out',jev=Spy('jev'),llm=Spy('llm'))
    assert result['selected_count']==2 and len(calls)==4
    assert {n for name,n in calls if name=='jev'}=={n for name,n in calls if name=='llm'}


def test_explicit_valid_cost_approval_passes_without_calling_providers(prepared):
    from app.services.priority_classifier import PriorityClassifier,PrioritySettings
    split,_=prepared;texts,_=load_dataset()
    j=PriorityClassifier(PrioritySettings(_env_file=None,api_key='fake-native-key'))
    l=LLMPriorityClassifier(Settings(_env_file=None,openai_api_key='fake-openai-key'),BaselineSettings(_env_file=None))
    quote=estimate_cost(split,texts,j,l)
    assert approve_full_run(quote,split,texts,quote['approval_sha256'],.20,j,l)


def test_approved_quote_is_invalidated_by_threshold_change(prepared):
    from app.services.priority_classifier import PriorityClassifier,PrioritySettings
    split,_=prepared;texts,_=load_dataset()
    j=PriorityClassifier(PrioritySettings(_env_file=None,api_key='fake-native-key'))
    l=LLMPriorityClassifier(Settings(_env_file=None,openai_api_key='fake-openai-key'),BaselineSettings(_env_file=None))
    quote=estimate_cost(split,texts,j,l)
    j.settings.confidence_threshold=.9
    with pytest.raises(ValueError,match='no longer matches'):
        approve_full_run(quote,split,texts,quote['approval_sha256'],.20,j,l)
