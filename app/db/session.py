from collections.abc import Iterator
from fastapi import HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session
from app.core.config import Settings
from app.db.models import SCHEMA


def make_engine(settings: Settings, *, migration: bool = False) -> Engine:
    secret = (settings.migration_database_url if migration else None) or settings.database_url
    if not secret or not secret.get_secret_value():
        raise ValueError("DATABASE_URL is required; no SQLite fallback is provided.")
    raw = secret.get_secret_value()
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://"):]
    url = make_url(raw)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("Only PostgreSQL with psycopg 3 is supported.")
    url = url.set(drivername="postgresql+psycopg")
    if url.host not in {None, "localhost", "127.0.0.1", "::1"} and url.query.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
        raise ValueError("Remote database connections require TLS (sslmode=require or verify-*).")
    return create_engine(url, pool_size=2, max_overflow=0, pool_pre_ping=True,
        isolation_level="REPEATABLE READ", connect_args={"connect_timeout": 5},
        execution_options={"schema_translate_map": {SCHEMA: settings.db_schema}})


def get_session(request: Request) -> Iterator[Session]:
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(503, detail={"code": "database_unconfigured", "message": "Configure PostgreSQL and apply migrations/seed explicitly."})
    with Session(engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
