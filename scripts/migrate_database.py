"""Explicit, checksummed, transactional migrations scoped to CoverageSignal."""
import hashlib
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.schema import CreateSchema
from app.core.config import Settings
from app.db.session import make_engine


def migrate(settings: Settings):
    engine=make_engine(settings,migration=True)
    schema=settings.db_schema
    try:
        with engine.begin() as conn:
            # Transaction-scoped lock prevents simultaneous migration runners.
            conn.execute(text('SELECT pg_advisory_xact_lock(hashtext(:name))'),{'name':f'{schema}:migrations'})
            conn.execute(CreateSchema(schema,if_not_exists=True))
            quoted=engine.dialect.identifier_preparer.quote_schema(schema)
            conn.execute(text(f'REVOKE ALL ON SCHEMA {quoted} FROM PUBLIC'))
            for role in ['anon','authenticated']:
                if conn.scalar(text('SELECT 1 FROM pg_roles WHERE rolname=:name'),{'name':role}):
                    conn.execute(text(f'REVOKE ALL ON SCHEMA {quoted} FROM {role}'))
            conn.execute(text(f'CREATE TABLE IF NOT EXISTS {quoted}._migrations (version text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())'))
            for path in sorted((Path(__file__).resolve().parents[1]/'db/migrations').glob('*.sql')):
                source=path.read_text(); checksum=hashlib.sha256(source.encode()).hexdigest()
                previous=conn.scalar(text(f'SELECT checksum FROM {quoted}._migrations WHERE version=:version'),{'version':path.name})
                if previous:
                    if previous!=checksum: raise ValueError(f'Applied migration checksum differs: {path.name}')
                    continue
                # Only schema identifiers are substituted, never user-entered SQL.
                # Execute complete files so PostgreSQL dollar-quoted functions/DO blocks stay intact.
                conn.connection.driver_connection.execute(source.replace('coveragesignal.',f'{quoted}.'),prepare=False)
                conn.execute(text(f'INSERT INTO {quoted}._migrations(version,checksum) VALUES (:version,:checksum)'),{'version':path.name,'checksum':checksum})
            conn.execute(text(f'REVOKE ALL ON ALL TABLES IN SCHEMA {quoted} FROM PUBLIC'))
            for role in ['anon','authenticated']:
                if conn.scalar(text('SELECT 1 FROM pg_roles WHERE rolname=:name'),{'name':role}):
                    conn.execute(text(f'REVOKE ALL ON ALL TABLES IN SCHEMA {quoted} FROM {role}'))
    finally:
        engine.dispose()


if __name__=='__main__':
    migrate(Settings())
    print('CoverageSignal migrations applied; other schemas were not modified.')
