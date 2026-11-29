"""Policy ingestion ends in draft/review, never automatic rule activation."""
from datetime import datetime,timezone
from typing import TypedDict
from uuid import uuid4
from langgraph.graph import StateGraph,START,END
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.db.models import PolicyDocument,RuleVersion
from app.db.seed import audit
from app.schemas.policies import ExtractionResult,PolicyPage,PolicyResponse
from app.services.policy_extractor import PolicyExtractor,extract_document_text,validate_candidate


class PolicyState(TypedDict,total=False):
    content: bytes
    filename: str
    content_type: str
    title: str
    policy_id: str
    pages: list
    extraction: ExtractionResult
    candidates: list
    trace: list[str]
    intermediate: dict
    result: PolicyResponse


def build_policy_graph(session: Session,settings: Settings,*,extractor=None):
    extractor=extractor or PolicyExtractor(settings)

    def extract_text(state):
        pages=extract_document_text(state['content'],state['filename'],state['content_type'],settings)
        return {'pages':pages,'policy_id':'POL-'+uuid4().hex,'trace':['extract_document_text'],'intermediate':{'extract_document_text':{'pageCount':len(pages),'pages':[p.model_dump() for p in pages]}}}

    def extract_rules(state):
        result=extractor.extract(state['pages'])
        return {'extraction':result,'trace':state['trace']+['extract_candidate_rules'],'intermediate':{**state['intermediate'],'extract_candidate_rules':result.model_dump(mode='json',by_alias=True)}}

    def validate(state):
        seen=set(); candidates=[]
        for proposal in state['extraction'].proposals:
            key=(proposal.source_page,proposal.source_passage,proposal.condition_json)
            if key in seen: continue
            seen.add(key)
            candidates.append(validate_candidate(proposal,state['pages'],state['policy_id'],extraction_status=state['extraction'].status,extraction_model=state['extraction'].model_id))
        return {'candidates':candidates,'trace':state['trace']+['validate_schema'],'intermediate':{**state['intermediate'],'validate_schema':[c.model_dump(mode='json',by_alias=True) for c in candidates]}}

    def queue(state):
        trace=state['trace']+['queue_for_human_review']
        details={'filename':state['filename'],'contentType':state['content_type'],'uploadedAt':datetime.now(timezone.utc).isoformat(),
            'extractionStatus':state['extraction'].status,'extractionModel':state['extraction'].model_id,'reason':state['extraction'].reason,
            'workflowTrace':trace,'workflowVersion':'policy-langgraph-v1','intermediateResults':state['intermediate']}
        session.add(PolicyDocument(id=state['policy_id'],title=state['title'],fictional=True,pages=[p.model_dump() for p in state['pages']],content=state['content'],details=details))
        for candidate in state['candidates']:
            # effective_date scalar is non-null; placeholder is storage-only for unapprovable candidates.
            from datetime import date
            session.add(RuleVersion(rule_id=candidate.rule_id,version=candidate.version,status=candidate.status,effective_date=candidate.effective_date or date(1970,1,1),data=candidate.model_dump(mode='json',by_alias=True)))
        audit(session,'policy_ingested',{'policyId':state['policy_id'],'extractionStatus':state['extraction'].status,'candidates':len(state['candidates'])})
        session.flush()
        return {'trace':trace,'result':PolicyResponse(id=state['policy_id'],title=state['title'],pages=state['pages'],candidates=state['candidates'],details=details)}

    graph=StateGraph(PolicyState)
    nodes=[('extract_document_text',extract_text),('extract_candidate_rules',extract_rules),('validate_schema',validate),('queue_for_human_review',queue)]
    for name,node in nodes: graph.add_node(name,node)
    graph.add_edge(START,nodes[0][0])
    for first,second in zip(nodes,nodes[1:]): graph.add_edge(first[0],second[0])
    graph.add_edge(nodes[-1][0],END)
    return graph.compile()


def run_policy_graph(session: Session,settings: Settings,*,content: bytes,filename: str,content_type: str,title: str,extractor=None) -> PolicyResponse:
    return build_policy_graph(session,settings,extractor=extractor).invoke({'content':content,'filename':filename,'content_type':content_type,'title':title})['result']
