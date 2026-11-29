"""Read-only, credential-free verification of the installed integration APIs."""
import inspect
import json
from importlib.metadata import version
from typesafe_sdk import Choice,ChoiceAnswer,RetryPolicy,SystemOneResponse,TypeSafeClient
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph

if __name__=='__main__':
    print(json.dumps({
        'versions':{name:version(name) for name in ['typesafe-sdk','langgraph','langchain-openai','langchain-core','openai','pymupdf']},
        'TypeSafeClient':str(inspect.signature(TypeSafeClient)),
        'TypeSafeClient.system_one':str(inspect.signature(TypeSafeClient.system_one)),
        'Choice':str(inspect.signature(Choice)),
        'ChoiceAnswerFields':list(ChoiceAnswer.model_fields),
        'ChoiceConfidenceRequired':ChoiceAnswer.model_fields['confidence'].is_required(),
        'SystemOneResponseFields':list(SystemOneResponse.model_fields),
        'RetryPolicy':str(inspect.signature(RetryPolicy)),
        'ChatOpenAI.with_structured_output':str(inspect.signature(ChatOpenAI.with_structured_output)),
        'StateGraph.compile':str(inspect.signature(StateGraph.compile)),
    },indent=2))
