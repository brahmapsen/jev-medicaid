import json
import os
from datetime import date
import httpx2
import pytest
from pydantic import ValidationError
from typesafe_sdk import TypeSafeClient
from app.schemas.priority_prediction import NarrativeInput
from app.services.priority_classifier import PriorityClassifier, PrioritySettings, LABELS
from scripts.run_priority_batch import run, ROOT

@pytest.fixture(autouse=True)
def isolate_priority_environment(monkeypatch):
    for name in list(os.environ):
        if name.startswith('PRIORITY_JEV_') or name == 'EVENTUM_JEV_API_KEY':
            monkeypatch.delenv(name, raising=False)


REQUEST=NarrativeInput(narrative='Renewal evidence is outstanding and the recorded deadline is 2026-11-20.',assessment_date=date(2026,11,15))


def payload(confidence=0.95,review='no_special_review',rconfidence=0.95):
    return {'model':'jev-sdk-test','usage':{'input_tokens':100,'output_tokens':0},'answers':{
        'priority':{'type':'choice','choice':'P1_URGENT','confidence':confidence,
                    'probabilities':{'P1_URGENT':0.96,'P2_PRIORITY':0.03,'P3_ROUTINE':0.01}},
        'review':{'type':'choice','choice':review,'confidence':rconfidence,
                  'probabilities':{review:0.99,('review_required' if review=='no_special_review' else 'no_special_review'):0.01}}}}


def classifier(body=None,status=200,handler=None,**settings):
    seen=[]
    def transport(request):
        seen.append(json.loads(request.content))
        if handler:return handler(request)
        return httpx2.Response(status,json=body if body is not None else payload())
    def factory(**kwargs):return TypeSafeClient(**kwargs,transport=httpx2.MockTransport(transport),compression=False)
    return PriorityClassifier(PrioritySettings(_env_file=None,api_key='unit-test-secret',**settings),client_factory=factory),seen


def test_official_sdk_roundtrip_and_input_allowlist():
    c,seen=classifier();r=c.classify(REQUEST)
    assert r.status=='predicted' and r.accepted_priority=='P1_URGENT'
    assert not r.abstained and not r.human_review_required
    assert r.input_tokens==100 and r.output_tokens==0 and r.api_cost_usd is None
    assert r.latency_ms>=0 and r.returned_model=='jev-sdk-test'
    assert seen[0]['state']=={'narrative':REQUEST.narrative,'assessment_date':'2026-11-15'}
    assert set(seen[0]['questions']['priority']['criteria'])==set(LABELS)
    prompt=json.dumps(seen[0]['questions'])
    assert 'MD-EX-' not in prompt and 'provisional_priority' not in prompt and 'annotations.jsonl' not in prompt
    assert 'U1:' in prompt and 'H07_LABEL_AMBIGUITY' in prompt


@pytest.mark.parametrize('conf,abstained',[(0.849,True),(0.85,False),(0.9,False)])
def test_experimental_threshold(conf,abstained):
    c,_=classifier(payload(conf));r=c.classify(REQUEST)
    assert r.abstained==abstained and r.predicted_priority=='P1_URGENT'
    assert r.threshold_validated is False
    if abstained:assert r.accepted_priority is None and r.human_review_required


def test_threshold_config_and_cost_estimate():
    c,_=classifier(payload(0.9),confidence_threshold=0.95,input_usd_per_million=0.042)
    r=c.classify(REQUEST)
    assert r.abstained and r.estimated_cost_usd==pytest.approx(0.0000042) and r.api_cost_usd is None


@pytest.mark.parametrize('review,confidence',[('review_required',0.99),('no_special_review',0.2)])
def test_review_is_independent_of_priority_confidence(review,confidence):
    c,_=classifier(payload(review=review,rconfidence=confidence));r=c.classify(REQUEST)
    assert r.confidence==0.95 and r.human_review_required and r.accepted_priority is None


@pytest.mark.parametrize('mutation',['missing','unknown','nan','sum','argmax','null_confidence','usage'])
def test_malformed_response(mutation):
    p=payload()
    a=p['answers']['priority']
    if mutation=='missing':p['answers'].pop('review')
    if mutation=='unknown':a['choice']='INVALID'
    if mutation=='nan':a['confidence']=float('nan')
    if mutation=='sum':a['probabilities']['P1_URGENT']=0.7
    if mutation=='argmax':a['choice']='P2_PRIORITY'
    if mutation=='null_confidence':a['confidence']=None
    if mutation=='usage':p['usage']['input_tokens']=-1
    # httpx JSON encoding rejects nan, so return a raw malformed JSON body for that case.
    if mutation=='nan':
        c,_=classifier(handler=lambda req:httpx2.Response(200,content=json.dumps(p).encode(),headers={'content-type':'application/json'}))
    else:c,_=classifier(p)
    r=c.classify(REQUEST)
    assert r.status=='error' and r.human_review_required and r.predicted_priority is None


@pytest.mark.parametrize('status',[401,403,429,500])
def test_api_errors_are_sanitized_without_retries(status):
    c,seen=classifier({'error':{'message':'unit-test-secret sensitive narrative'}},status=status)
    r=c.classify(REQUEST)
    assert r.status=='error' and r.http_status==status and len(seen)==1
    assert 'unit-test-secret' not in r.model_dump_json() and 'sensitive narrative' not in r.model_dump_json()


@pytest.mark.parametrize('error',[httpx2.ReadTimeout,httpx2.ConnectError])
def test_timeout_connection(error):
    def handler(req):raise error('private raw error',request=req)
    c,_=classifier(handler=handler)
    assert c.classify(REQUEST).error_code in {'timeout','connection_failure'}


def test_missing_credentials_and_input_validation():
    c=PriorityClassifier(PrioritySettings(_env_file=None,api_key=''))
    assert c.classify(REQUEST).error_code=='missing_credentials'
    with pytest.raises(ValidationError):NarrativeInput(narrative=' ',assessment_date=date.today())
    with pytest.raises(ValidationError):NarrativeInput(narrative='x',assessment_date=date.today(),provisional_priority='P1_URGENT')


def test_batch_dry_run_and_large_call_guard(tmp_path):
    c,seen=classifier()
    path=ROOT/'datasets/maryland_magi_adults/v0.1.0/narratives.jsonl'
    result=run(path,tmp_path/'dry',classifier=c)
    assert result['api_calls']==0 and seen==[]
    with pytest.raises(ValueError,match='approval'):run(path,tmp_path/'large',limit=200,live=True,classifier=c)
    assert seen==[]


def test_batch_predictions_do_not_read_labels(tmp_path):
    c,seen=classifier()
    path=ROOT/'datasets/maryland_magi_adults/v0.1.0/narratives.jsonl'
    result=run(path,tmp_path/'pred',limit=2,live=True,classifier=c)
    assert result['attempted']==2 and len(seen)==2
    rows=[json.loads(x) for x in (tmp_path/'pred/predictions.jsonl').read_text().splitlines()]
    assert all('rationale' not in r and 'provisional_priority' not in r for r in rows)
    assert all(set(x['state'])=={'narrative','assessment_date'} for x in seen)
    with pytest.raises(FileExistsError):run(path,tmp_path/'pred',classifier=c)


def test_batch_rejects_annotation_input_before_calls(tmp_path):
    c,seen=classifier()
    path=tmp_path/'input';path.mkdir()
    f=path/'narratives.jsonl'
    f.write_text(json.dumps({'case_id':'MD-SYN-0001','narrative':'text','provisional_priority':'P1_URGENT'}))
    with pytest.raises(ValidationError):run(f,tmp_path/'output',live=True,classifier=c)
    assert seen==[]


def test_prediction_schema_rejects_route_that_bypasses_review():
    from app.schemas.priority_prediction import PriorityPrediction
    c,_=classifier(payload(0.2))
    data=c.classify(REQUEST).model_dump()
    data['accepted_priority']='P1_URGENT'
    with pytest.raises(ValidationError):PriorityPrediction.model_validate(data)


def test_environment_credentials_and_config(monkeypatch):
    monkeypatch.setenv('EVENTUM_JEV_API_KEY','eventum-unit-secret')
    monkeypatch.setenv('TYPESAFE_API_KEY','fallback-unit-secret')
    monkeypatch.setenv('PRIORITY_JEV_CONFIDENCE_THRESHOLD','0.91')
    settings=PrioritySettings(_env_file=None)
    assert settings.api_key.get_secret_value()=='eventum-unit-secret'
    assert settings.confidence_threshold==0.91
    assert 'eventum-unit-secret' not in repr(settings)
