# Stage 1 results

Implemented and stopped at Stage 1: frontend inspection, architecture and complete proposed route inventory, modular FastAPI scaffold, environment configuration, camelCase health DTO, demo-only startup guard and CORS.

Backend location: /home/bsen/hlth/cipprojs/cvrg. The earlier temporary coveragesignal-api directory was moved here and removed after confirming no collisions. Frontend git status remained clean. No Stage 2 business code has been implemented.

## Verification

- Python 3.13.5; uv-created local virtual environment and uv.lock.
- `.venv/bin/python -m pytest -q`: **5 passed in 0.27s**, one upstream Starlette warning that httpx TestClient support is deprecated in favor of httpx2.
- Tests cover health response, stage boundary (business routes absent), OpenAPI/docs, approved/disallowed CORS origins and rejection of non-demo startup.
- Uvicorn started on http://127.0.0.1:8000; live curl returned `{"status":"ok","service":"CoverageSignal AI","stage":1,"demoOnly":true}`.
- Environment required elevated execution for uv cache access, local server socket binding and TestClient execution. The sandboxed TestClient run hung; the elevated run completed successfully.

## Commands

```bash
cd /home/bsen/hlth/cipprojs/cvrg
uv sync --locked --group dev
uv run pytest -q
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
curl -s http://127.0.0.1:8000/health
```

## Limitations and next stage

Only /health is implemented; /docs and /openapi.json are available. Database, seeded cases, deterministic rules, admin checks, business DTOs, AI integrations and application endpoints remain deferred. No credentials are needed for Stage 1. Proposed contracts live in docs; business modules are intentionally marked placeholders. The frontend still uses its local mock and requires separately authorized adapter work to use HTTP. Dependency warning recorded above does not fail the tests.

Stage 2 after explicit approval: SQLAlchemy/PostgreSQL schema scoped to CoverageSignal in the shared Supabase database, stable 32-case seed/reset, illustrative versioned renewal rules, core case/assessment/dashboard/worklist reads and API demonstrations with meaningful automated tests. Stage 3 and Stage 4 each retain separate approval boundaries.

## Files created

All listed files are new backend files; no frontend files were modified.

- `.env.example`
- `.gitignore`
- `README.md`
- `app/__init__.py`
- `app/api/__init__.py`
- `app/api/beneficiary.py`
- `app/api/cases.py`
- `app/api/dashboard.py`
- `app/api/documents.py`
- `app/api/followups.py`
- `app/api/policies.py`
- `app/api/rules.py`
- `app/api/system.py`
- `app/core/__init__.py`
- `app/core/config.py`
- `app/core/security.py`
- `app/data/sample_policies/.gitkeep`
- `app/db/__init__.py`
- `app/db/models.py`
- `app/db/seed.py`
- `app/db/session.py`
- `app/main.py`
- `app/schemas/__init__.py`
- `app/schemas/base.py`
- `app/schemas/system.py`
- `app/services/__init__.py`
- `app/services/case_assessment.py`
- `app/services/jev_classifier.py`
- `app/services/policy_extractor.py`
- `app/services/rules_engine.py`
- `app/workflows/__init__.py`
- `app/workflows/case_graph.py`
- `app/workflows/policy_graph.py`
- `docs/api-contracts.md`
- `docs/architecture.md`
- `pyproject.toml`
- `scripts/.gitkeep`
- `tests/__init__.py`
- `tests/test_scaffold.py`
- `uv.lock`
- `docs/stage-1-results.md`

## Deployment design revision

Per user direction, PostgreSQL in the existing shared Supabase database replaces SQLite. The API targets Render, using RiskSignal's hosting and psycopg connection conventions. Updated architecture, README, .env.example and database module descriptions. Plan six new tables in a dedicated coveragesignal schema; do not modify RiskSignal tables. No migrations, connections, deployment or Stage 2 implementation were performed. This revision changes documentation and placeholder text only; prior scaffold test results still describe the unchanged executable application.
