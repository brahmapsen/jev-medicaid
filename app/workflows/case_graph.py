"""Synchronous LangGraph workflow; AI cannot modify deterministic results."""
from copy import deepcopy
from typing import TypedDict
from sqlalchemy.orm import Session
from langgraph.graph import START, END, StateGraph
from app.core.config import Settings
from app.schemas.rules import AssessmentResult
from app.services.jev_classifier import JevClassifier
from app.services.explanations import GroundedExplainer
from app.services.case_assessment import calculate,find_case,persist_assessment


class CaseState(TypedDict,total=False):
    case_id: str
    case: object
    deterministic: dict
    classifications: list[dict]
    result: AssessmentResult
    trace: list[str]
    intermediate: dict


def build_case_graph(session: Session,settings: Settings,*,classifier=None,explainer=None):
    classifier=classifier or JevClassifier(settings)
    explainer=explainer or GroundedExplainer(settings)

    def load_case(state):
        row=find_case(session,state['case_id'],lock=True)
        payload={'caseId':row.id,'referenceDate':row.reference_date.isoformat(),'documentEvidence':deepcopy(row.data.get('documentEvidence',{}))}
        return {'case':row,'trace':['load_case'],'intermediate':{'load_case':payload}}

    def evaluate(state):
        _,result=calculate(session,state['case'])
        return {'deterministic':result.model_dump(mode='json',by_alias=True),'trace':state['trace']+['evaluate_approved_rules'],
            'intermediate':{**state['intermediate'],'evaluate_approved_rules':result.model_dump(mode='json',by_alias=True)}}

    def classify(state):
        baseline=AssessmentResult.model_validate(state['deterministic'])
        results=[]
        row=state['case']
        for requirement in row.data['documentationRequirements']:
            if not requirement.get('metadata'): continue
            document_id=requirement['id']
            evidence=row.data.get('documentEvidence',{}).get(document_id,{})
            text=evidence.get('text','')
            for task in ['document_type','evidence_sufficiency']:
                classification=classifier.classify(task,text=text,requested_evidence=requirement['name'])
                classification.document_id=document_id
                results.append(classification.model_dump(mode='json',by_alias=True))
        # No beneficiary names or case identifiers are sent to Jev.
        facts={k:v for k,v in baseline.input_facts.items() if k!='priorityPolicy'}
        results.append(classifier.classify('follow_up',facts=facts,risk_flags=baseline.risk_flags).model_dump(mode='json',by_alias=True))
        return {'classifications':results,'trace':state['trace']+['classify_evidence_with_jev'],
            'intermediate':{**state['intermediate'],'classify_evidence_with_jev':deepcopy(results)}}

    def actions(state):
        result=AssessmentResult.model_validate(deepcopy(state['deterministic']))
        result.classifications=deepcopy(state['classifications'])
        # Operational suggestions remain separate from deterministic priority/flags/actions.
        for classification in result.classifications:
            if classification['task']=='follow_up' and classification['label']:
                result.operational_recommendations.append({'action':classification['label'],'source':classification['status'],'humanReviewRequired':classification['humanReviewRequired']})
            if classification['task']=='evidence_sufficiency' and classification['label'] in {'Unrelated','Incomplete','Uncertain'}:
                result.operational_recommendations.append({'action':'Human review of evidence required','documentId':classification.get('documentId'),'source':classification['status'],'humanReviewRequired':True})
        text,source,generation=explainer.generate(result)
        result.explanation=text;result.explanation_source=source;result.explanation_generation=generation
        return {'result':result,'trace':state['trace']+['generate_recommended_actions'],
            'intermediate':{**state['intermediate'],'generate_recommended_actions':{'deterministicActions':result.recommended_actions,'operationalRecommendations':result.operational_recommendations,'explanationGeneration':generation}}}

    def save(state):
        result=state['result']
        baseline=AssessmentResult.model_validate(state['deterministic'])
        for name in ['input_facts','rule_results','risk_flags','priority','priority_reasons','recommended_actions']:
            if getattr(result,name)!=getattr(baseline,name):
                raise RuntimeError('Workflow attempted to override deterministic rules or evidence.')
        result.workflow_trace=state['trace']+['save_assessment']
        result.intermediate_results=state['intermediate']
        result.workflow_version='case-langgraph-v1'
        persist_assessment(session,result)
        return {'result':result,'trace':result.workflow_trace}

    graph=StateGraph(CaseState)
    nodes=[('load_case',load_case),('evaluate_approved_rules',evaluate),('classify_evidence_with_jev',classify),('generate_recommended_actions',actions),('save_assessment',save)]
    for name,node in nodes: graph.add_node(name,node)
    graph.add_edge(START,nodes[0][0])
    for first,second in zip(nodes,nodes[1:]): graph.add_edge(first[0],second[0])
    graph.add_edge(nodes[-1][0],END)
    return graph.compile()


def run_case_graph(session: Session,case_id: str,settings: Settings,**kwargs) -> AssessmentResult:
    return build_case_graph(session,settings,**kwargs).invoke({'case_id':case_id})['result']
