import pytest
from app.core.config import Settings
from app.db.session import make_engine


def test_requires_postgres_and_remote_tls():
    for value in ['sqlite:///:memory:', 'postgresql://user:password@remote.example/db']:
        with pytest.raises(ValueError): make_engine(Settings(_env_file=None,database_url=value))
    with pytest.raises(ValueError): make_engine(Settings(_env_file=None))
    engine=make_engine(Settings(_env_file=None,database_url='postgres://user:password@remote.example/db?sslmode=require'))
    assert engine.url.drivername=='postgresql+psycopg'
    assert engine.url.query['sslmode']=='require'
    engine.dispose()


def test_schema_scope_and_secret_redaction():
    from pydantic import ValidationError
    for schema in ['public','risk','coveragesignal; DROP TABLE public.care_alerts']:
        with pytest.raises(ValidationError): Settings(_env_file=None,db_schema=schema)
    settings=Settings(_env_file=None,database_url='postgresql://secret-password@localhost/db',admin_api_key='secret-key')
    assert 'secret-password' not in repr(settings) and 'secret-key' not in repr(settings)


def test_admin_disabled_by_default():
    from fastapi.testclient import TestClient
    from app.main import create_app
    with TestClient(create_app(Settings(_env_file=None))) as client:
        assert client.post('/api/v1/demo/reset',json={}).status_code==403
