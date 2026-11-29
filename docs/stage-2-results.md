# Stage 2 review report

Stage 2 is complete; work stops before Stage 3. All source changes are confined to `/home/bsen/hlth/cipprojs/cvrg`; private PostgreSQL runtime data lives under `/tmp/cvrg-stage2-pg` and its owner-only socket directory `/tmp/cvrg-stage2-socket`. Neither `risk` nor `cvrgweb` was modified. No Supabase connection, migration or deployment occurred.

## Implemented

- SQLAlchemy 2 / psycopg 3 PostgreSQL persistence; six application tables plus checksummed migration ledger in the CoverageSignal schema. Explicit, transactional, advisory-locked migrations; no automatic startup DDL/seed.
- Deterministic 32-case synthetic seed matching every original frontend field, plus clearly synthetic household/income/conflict/outreach facts. Stable date offsets and IDs. Admin-protected seed/reset; reset retains rule history and audit records and refuses unexpected data.
- Eight illustrative approved demo workflow rules: 30/7-day deadlines, missing documents, changed income, changed household, conflicting information, unanswered outreach, overdue incomplete renewal. No actual state policy or eligibility decisions.
- Validated declarative conditions with nine operators, bounded condition trees, three-valued evaluation and exact rule/source/version provenance. Workflow priority thresholds are configurable and snapshotted with assessments.
- Persisted deterministic assessments; historical snapshots survive subsequent rule-version changes. Current dashboard/worklist priorities always recalculate from database facts and current approved effective rules, without requiring a prior assessment.
- Thirteen documented endpoint paths: health; demo status/reset; cases list/detail/documents/activity/assess/assessments; dashboard summary; worklist; follow-up reads; rule evaluation preview. Typed Pydantic output, validation, CORS and sanitized DB errors. Transactions commit before response delivery.
- Initial audit entries for seed/reset/assessments. Private non-exposed schema design and bounded DB pool for shared Supabase compatibility.

## Verification

Full command (local disposable PostgreSQL 16, no paid AI):

```bash
cd /home/bsen/hlth/cipprojs/cvrg
TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439' uv run pytest -q
```

**50 passed in 5.44s**, one upstream Starlette/httpx TestClient deprecation warning. Coverage includes all operators, unknown facts, boolean/numeric separation, compound truth states, date boundaries, source provenance, draft/approval/effective-date scoping, uniqueness of approved versions, immutable historical assessment snapshots, foreign keys, seed/reset determinism and refusal/rollback, shared dashboard/worklist metrics, active-case metrics, input/error/CORS/admin checks, TLS/schema validation, checksummed idempotent migrations and parity with every frontend seed field.

The running server uses a separate `coveragesignal_demo` database in that isolated cluster. Live HTTP checks and persisted responses are in [stage-2-api-responses.json](stage-2-api-responses.json). Actual results for reference 2026-11-04:

- Cases: 32. Priorities: 11 High, 11 Medium, 10 Low.
- Due within 7 days: 1; within 30 days: 18. Documentation gaps: 26 cases; pending tasks: 26.
- CASE-001: five days remaining, High; matched deadline_30_days, deadline_7_days and missing_documents; assessment saved and retrieved from history.
- CASE-003: matched income_changed and household_changed in addition to deadline/document flags.
- AI classifications explicitly return not_evaluated; no AI credentials or calls were used.
- Integration fixtures also demonstrate complete documents at 25 days (Low) and acceptance/completion followed by priority recalculation (CASE-001 High -> Medium). These fixture changes use DB services, not upload/review APIs that are deferred.

## Run/reproduce

```bash
cd /home/bsen/hlth/cipprojs/cvrg
uv sync --locked --group dev
# Configure private .env first for any new database; review SQL before shared deployment.
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
# In a second terminal:
uv run python -m scripts.demonstrate_stage2
```

The review server is already running at http://127.0.0.1:8001/docs, so no second server process is needed. Existing local `.env` is mode 0600, gitignored and contains a generated admin key and local-only DB URL. Unit-only `uv run pytest -q` skips integration tests unless TEST_DATABASE_URL is set; do not treat that as full verification.

If the isolated review cluster has stopped, restart it using the installed PostgreSQL binaries:

```bash
/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/cvrg-stage2-pg -l /tmp/cvrg-stage2-pg/server.log -o "-h '' -k /tmp/cvrg-stage2-socket -p 55439" start
```

This cluster accepts only local peer-authenticated Unix-socket connections; TCP is disabled. Its /tmp storage is temporary and is not a deployment database. The setup/test/server tools required elevated execution because the sandbox restricts socket access. No external database credentials were read.

## Limitations and next stage

Supabase migrations and Render deployment are unapplied; SQL is reviewable and local PostgreSQL verifies behavior. There is no frontend HTTP adapter or general user authentication. Jev/LangGraph/OpenAI/policy extraction, document upload/review, task mutation, portal messages and rule approval/version-management endpoints remain deferred. Existing approval/version semantics are implemented and tested in DB/engine, not via a human review API yet. Rule history supports immediate activation; scheduled future-version promotion needs review in Stage 3. Read projections use multiple queries per case, acceptable at 32 records but requiring batching at scale. Audit coverage is initial, with full mutation auditing in Stage 4. Synthetic priorities are workflow heuristics, never coverage-loss probabilities.

Stage 3 only after explicit approval: verify the actual typesafe-sdk API; implement real typed Jev classification with explicit failure/mock provenance, confidence routing, LangGraph case/policy orchestration and grounded LangChain/OpenAI rule extraction from a fictional document; demonstrate components independently and together. Stage 4 retains its separate approval boundary for remaining endpoints, evaluation dataset, comprehensive audit/tests and Render deployment configuration.

## Files created

- `app/schemas/cases.py`
- `app/schemas/rules.py`
- `app/services/dashboard.py`
- `app/data/priority_policy.json`
- `db/migrations/001_initial.sql`
- `scripts/migrate_database.py`
- `scripts/seed_database.py`
- `scripts/demonstrate_stage2.py`
- `tests/conftest.py`
- `tests/test_rules.py`
- `tests/test_stage2.py`
- `tests/test_config.py`
- `tests/fixtures/frontend_seed_2026-11-04.json`
- `tests/fixtures/README.md`
- `docs/stage-2-api-responses.json`
- `docs/stage-2-results.md`

## Files modified

- `app/main.py`
- `app/api/system.py`
- `app/api/cases.py`
- `app/api/dashboard.py`
- `app/api/followups.py`
- `app/api/rules.py`
- `app/core/config.py`
- `app/core/security.py`
- `app/db/models.py`
- `app/db/session.py`
- `app/db/seed.py`
- `app/services/case_assessment.py`
- `app/services/rules_engine.py`
- `app/schemas/system.py`
- `tests/test_scaffold.py`
- `pyproject.toml`
- `uv.lock`
- `.env.example`
- `README.md`
- `docs/architecture.md`
- `docs/api-contracts.md`

Local-only artifacts: `.venv` and ignored `.env`; PostgreSQL data/socket/logs under the task-specific /tmp directories. No frontend or RiskSignal files were changed.
