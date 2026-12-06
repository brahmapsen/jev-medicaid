import json
import httpx2
import pytest
from typesafe_sdk import TypeSafeClient
from app.core.config import Settings
from app.services.jev_classifier import JevClassifier


def real_sdk_classifier(payload=None,*,status=200,threshold=0.8,handler=None):
    seen=[]
    def transport(request):
        seen.append(json.loads(request.content))
        if handler: return handler(request)
        return httpx2.Response(status,json=payload)
    def factory(**kwargs):
        return TypeSafeClient(**kwargs,transport=httpx2.MockTransport(transport),compression=False)
    settings=Settings(_env_file=None,jev_mode='live',typesafe_api_key='test-secret-not-a-real-key',jev_confidence_threshold=threshold)
    return JevClassifier(settings,client_factory=factory),seen


def response(label='Proof of income',confidence=0.95):
    return {'model':'jev-sdk-mocked-model','usage':{'input_tokens':20,'output_tokens':1},'answers':{'result':{'type':'choice','choice':label,'confidence':confidence,'probabilities':{label:1.0}}}}


def test_real_sdk_choice_roundtrip_and_request_shape():
    classifier,seen=real_sdk_classifier(response())
    result=classifier.classify('document_type',text='Fictional pay stub, wages 1234')
    assert result.status=='evaluated' and result.label=='Proof of income'
    assert result.confidence==0.95 and result.model_id=='jev-sdk-mocked-model'
    assert result.probabilities=={'Proof of income':1.0}
    assert not result.human_review_required
    assert seen[0]['questions']['result']['type']=='choice'
    assert 'Uncertain' in seen[0]['questions']['result']['criteria']
    assert seen[0]['state']['fictional'] is True


@pytest.mark.parametrize('task,label', [('follow_up','Request missing documents'),('evidence_sufficiency','Unrelated')])
def test_other_task_labels(task,label):
    classifier,_=real_sdk_classifier(response(label))
    result=classifier.classify(task,text='Recipe for soup',requested_evidence='Proof of income',facts={'missingDocumentCount':1},risk_flags=['missing_documents'])
    assert result.label==label and result.status=='evaluated'
    if label=='Unrelated': assert result.human_review_required


@pytest.mark.parametrize('label,confidence', [('Uncertain',0.99),('Proof of income',0.2)])
def test_uncertainty_and_missing_confidence_route_to_human(label,confidence):
    classifier,_=real_sdk_classifier(response(label,confidence))
    result=classifier.classify('document_type',text='Fictional description')
    assert result.status=='evaluated' and result.human_review_required


def test_configurable_threshold():
    classifier,_=real_sdk_classifier(response(confidence=0.9),threshold=0.95)
    assert classifier.classify('document_type',text='Pay stub').human_review_required


@pytest.mark.parametrize('payload', [response('Invented label'),{'model':'jev','answers':{}},response(confidence=5),{'bad':'response'}])
def test_invalid_sdk_output_fails_closed(payload):
    classifier,_=real_sdk_classifier(payload)
    result=classifier.classify('document_type',text='Pay stub')
    assert result.status=='not_evaluated' and result.label is None and result.human_review_required


@pytest.mark.parametrize('status',[401,429,503])
def test_api_failures_explicit_without_leaking_provider_messages(status):
    classifier,seen=real_sdk_classifier({'error':{'message':'sensitive-provider-message test-secret-not-a-real-key'}},status=status)
    result=classifier.classify('document_type',text='Pay stub')
    assert result.status=='not_evaluated' and result.label is None
    assert 'sensitive-provider-message' not in result.reason and 'test-secret' not in result.reason
    assert len(seen)==1  # verified SDK retry configuration is zero


def test_connection_failure():
    def failure(request): raise httpx2.ConnectError('offline',request=request)
    classifier,_=real_sdk_classifier(handler=failure)
    assert classifier.classify('document_type',text='Pay stub').status=='not_evaluated'


def test_modes_and_mock_provenance():
    disabled=JevClassifier(Settings(_env_file=None))
    assert disabled.classify('document_type',text='Pay stub').status=='not_evaluated'
    missing=JevClassifier(Settings(_env_file=None,jev_mode='live'))
    assert missing.classify('document_type',text='Pay stub').status=='not_evaluated'
    mock=JevClassifier(Settings(_env_file=None,jev_mode='deterministic_mock'))
    result=mock.classify('evidence_sufficiency',text='Recipe for soup',requested_evidence='Income verification')
    assert result.status=='deterministic_mock' and result.label=='Unrelated'
    assert result.confidence is None and result.human_review_required
    assert mock.classify('evidence_sufficiency',text='Pay stub').status=='not_evaluated'
    assert mock.classify('follow_up').status=='not_evaluated'
    assert mock.classify('document_type').status=='not_evaluated'


def test_sdk_rejects_missing_choice_confidence_explicitly():
    classifier,_=real_sdk_classifier(response(confidence=None))
    result=classifier.classify('document_type',text='Pay stub')
    assert result.status=='not_evaluated' and result.human_review_required and result.confidence is None


def test_evaluation_metrics_do_not_hide_provider_failures():
    from scripts.evaluate_jev import evaluate
    settings=Settings(_env_file=None,jev_mode='deterministic_mock')
    result=evaluate(settings)
    assert result['mode']=='deterministic_mock' and result['metrics']['total']==18
    assert result['metrics']['correct']==18 and result['metrics']['uncertainLabels']==1
    failed=evaluate(Settings(_env_file=None))
    assert failed['metrics']['notEvaluated']==18
    assert failed['metrics']['accuracyAllExamples']==0 and failed['metrics']['accuracyEvaluated'] is None
