import pytest


@pytest.fixture(autouse=True)
def disable_ambient_provider_configuration(monkeypatch):
    for name in ['EVENTUM_JEV_API_KEY','TYPESAFE_API_KEY','OPENAI_API_KEY','JEV_MODE','OPENAI_MODE','TYPESAFE_BASE_URL','OPENAI_BASE_URL','LANGSMITH_API_KEY']:
        monkeypatch.delenv(name,raising=False)
    monkeypatch.setenv('LANGSMITH_TRACING','false')
