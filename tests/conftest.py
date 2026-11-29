import os
from datetime import date
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.db.seed import seed_database
from app.db.session import make_engine
from app.main import create_app
from scripts.migrate_database import migrate


@pytest.fixture(autouse=True)
def disable_ambient_provider_configuration(monkeypatch):
    for name in ['TYPESAFE_API_KEY','OPENAI_API_KEY','JEV_MODE','OPENAI_MODE','TYPESAFE_BASE_URL','OPENAI_BASE_URL','LANGSMITH_API_KEY']:
        monkeypatch.delenv(name,raising=False)
    monkeypatch.setenv('LANGSMITH_TRACING','false')


@pytest.fixture
def database():
    url=os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('Set TEST_DATABASE_URL to an isolated PostgreSQL test database; no production fallback.')
    # Tests never load .env or DATABASE_URL and only drop the schema they just generated.
    settings=Settings(_env_file=None,database_url=url,migration_database_url=url,db_schema='coveragesignal_test_'+uuid4().hex,admin_api_key='stage2-test-admin')
    migrate(settings)
    engine=make_engine(settings)
    with Session(engine) as session,session.begin(): seed_database(session,date(2026,11,4))
    yield settings,engine
    with engine.begin() as conn:
        quoted=engine.dialect.identifier_preparer.quote_schema(settings.db_schema)
        conn.execute(text(f'DROP SCHEMA {quoted} CASCADE'))
    engine.dispose()


@pytest.fixture
def api(database):
    settings,engine=database
    with TestClient(create_app(settings)) as client: yield client,engine
