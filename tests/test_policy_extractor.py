from pathlib import Path
import json
import pytest
import pymupdf
from langchain_core.runnables import RunnableLambda
from app.core.config import Settings
from app.schemas.policies import CandidateProposal,PolicyPage
from app.services.policy_extractor import PolicyExtractor,PolicyInputError,extract_document_text,validate_candidate,SAMPLE_PASSAGE

SAMPLE=Path(__file__).resolve().parents[1]/'app/data/sample_policies/fictional_renewal_policy.txt'


def sample(settings=None):
    settings=settings or Settings(_env_file=None,openai_mode='deterministic_mock')
    return extract_document_text(SAMPLE.read_bytes(),'fictional.txt','text/plain',settings)


def good_proposal():
    return PolicyExtractor(Settings(_env_file=None,openai_mode='deterministic_mock')).extract(sample()).proposals[0]


def validate(proposal,pages=None):
    return validate_candidate(proposal,pages or sample(),'POL-test',extraction_status='evaluated',extraction_model='mocked-openai')


def test_text_and_mock_candidates_are_draft_or_needs_review():
    result=PolicyExtractor(Settings(_env_file=None,openai_mode='deterministic_mock')).extract(sample())
    assert result.status=='deterministic_mock'
    assert [validate(p).status for p in result.proposals]==['draft','needs_review']
    assert validate(result.proposals[0]).source_passage==SAMPLE_PASSAGE
    assert PolicyExtractor(Settings(_env_file=None)).extract(sample()).status=='not_evaluated'
    assert PolicyExtractor(Settings(_env_file=None,openai_mode='live')).extract(sample()).status=='not_evaluated'


def test_pdf_pages_preserved():
    document=pymupdf.open()
    for text in ['FICTIONAL PAGE ONE','FICTIONAL PAGE TWO']:
        page=document.new_page();page.insert_text((72,72),text)
    content=document.tobytes();document.close()
    pages=extract_document_text(content,'example.pdf','application/pdf',Settings(_env_file=None))
    assert len(pages)==2 and pages[1].page==2 and 'PAGE TWO' in pages[1].text


@pytest.mark.parametrize('content,filename,mime',[(b'not pdf','policy.pdf','application/pdf'),(b'abc','policy.exe','text/plain'),(b'\xff','policy.txt','text/plain'),(b'abc\x00','policy.txt','text/plain'),(b'','policy.txt','text/plain')])
def test_upload_rejections(content,filename,mime):
    with pytest.raises(PolicyInputError): extract_document_text(content,filename,mime,Settings(_env_file=None))


def test_limits_and_scanned_pdf():
    with pytest.raises(PolicyInputError): extract_document_text(b'long text','x.txt','text/plain',Settings(_env_file=None,max_upload_bytes=3))
    with pytest.raises(PolicyInputError): extract_document_text(b'one\ftwo','x.txt','text/plain',Settings(_env_file=None,max_policy_pages=1))
    with pytest.raises(PolicyInputError): extract_document_text(b'abc','x.txt','text/plain',Settings(_env_file=None,max_policy_characters=2))
    document=pymupdf.open();document.new_page();content=document.tobytes();document.close()
    with pytest.raises(PolicyInputError,match='No extractable text'): extract_document_text(content,'x.pdf','application/pdf',Settings(_env_file=None))


@pytest.mark.parametrize('change',[
    {'source_page':2},{'source_passage':'Invented passage'},{'effective_date':'2028-01-01'},
    {'effective_date':None},{'condition_json':'not JSON'},{'condition_json':'[]'},
    {'condition_json':'{"fact":"unknown","operator":"eq","value":true}'},
    {'condition_json':'{"fact":"renewalDueDate","operator":"days_until","comparison":"lte","value":999}'},
    {'condition_json':'{"fact":"renewalDueDate","operator":"eval","value":10}'},
    {'needs_review':True,'review_reason':'Ambiguous'},
])
def test_unsupported_unquoted_or_ambiguous_rules_need_review(change):
    result=validate(good_proposal().model_copy(update=change))
    assert result.status=='needs_review' and result.needs_review_reasons


def test_langchain_openai_structured_pipeline_uses_validated_schema():
    seen=[]
    class Model:
        def __init__(self,**kwargs): seen.append(kwargs)
        def with_structured_output(self,schema,**kwargs):
            assert schema.__name__=='CandidateBatch' and kwargs=={'method':'json_schema','strict':True}
            return RunnableLambda(lambda prompt:{'candidates':[good_proposal().model_dump(by_alias=True)]})
    extractor=PolicyExtractor(Settings(_env_file=None,openai_mode='live',openai_api_key='test-key'),model_factory=Model)
    result=extractor.extract(sample())
    assert result.status=='evaluated' and validate(result.proposals[0]).status=='draft'
    assert seen[0]['max_retries']==0 and seen[0]['model']=='gpt-4o-mini'


def test_provider_failure_or_invalid_batch_never_activates_rules():
    class Model:
        def __init__(self,**kwargs): pass
        def with_structured_output(self,*args,**kwargs):
            return RunnableLambda(lambda _: {'invented':'response'})
    result=PolicyExtractor(Settings(_env_file=None,openai_mode='live',openai_api_key='test-key'),model_factory=Model).extract(sample())
    assert result.status=='failed' and result.proposals==[]


def test_citation_from_wrong_chunk_is_held_for_review():
    class Model:
        def __init__(self,**kwargs): pass
        def with_structured_output(self,*args,**kwargs):
            return RunnableLambda(lambda _: {'candidates':[good_proposal().model_copy(update={'source_page':2}).model_dump()]})
    result=PolicyExtractor(Settings(_env_file=None,openai_mode='live',openai_api_key='test-key'),model_factory=Model).extract(sample())
    assert result.proposals[0].needs_review


def test_inclusive_window_cannot_include_overdue_cases():
    proposal=good_proposal().model_copy(update={'condition_json':'{"fact":"renewalDueDate","operator":"days_until","comparison":"lte","value":10}'})
    assert validate(proposal).status=='needs_review'
