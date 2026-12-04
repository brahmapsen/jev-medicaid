# Stage 4 review report

The agreed four-stage synthetic backend MVP is implemented. Source changes are confined to `/home/bsen/hlth/cipprojs/cvrg`; RiskSignal and frontend source remain unchanged. No Supabase migration, Render deployment, GitHub push or container registry push occurred. Existing `bps_database` was not accessed. The local migration was applied only to the separate coveragesignal_demo database through its private Unix socket.

## Implemented

- All originally requested API endpoints, plus the frontend's document request/review, case note/review/status, directory/activity and demo-state contracts. Added bounded fictional fact editing, protected file download and audit/readiness endpoints. OpenAPI exposes **38 paths**.
- Case PDFs/PNG/JPEG uploads with matching filename/MIME/signature validation, bounded bytes/pages/text/image pixels and corrupt/encrypted-file rejection. Uploads persist in the existing event table; no new application table or local-disk storage dependency. Original versions remain until scoped reset. PDF text is available to classification; no invented image OCR.
- Human document acceptance/correction/resubmission; case status transition guards; follow-up creation/completion; beneficiary renewal/messages; case facts/notes/reviews. Provider classifications never accept documents or override deterministic priority.
- Transactional audit entries for all case/document/task/message changes and existing policy/rule/classification/assessment operations. Actor/timestamp/IDs/request correlation and appropriate before/after facts are retained. DB trigger blocks audit UPDATE/DELETE; reset retains audits. Raw message/file content is not duplicated into audit payloads.
- Structured content-free request logs, X-Request-ID/no-store/nosniff headers, early Content-Length and streamed/chunked-body limits. Uvicorn access logging is disabled in the Docker command and recommended local command so raw query strings are not duplicated into access logs.
- Five batched queries for full case/worklist/dashboard projections, checked by a query-count test. Shared active-case definitions are selectable through activeOnly on worklist/cases/tasks. Frontend seed and optional-field compatibility remain tested.
- Eighteen hand-labeled synthetic Jev evaluation examples, explicit mock/live runner, coverage/accuracy/uncertainty/review/disagreement reporting and real measured results.
- Non-root Docker image with pinned uv and locked dependencies; .env excluded. Render Blueprint uses the existing Supabase database, readiness checks, exact Vercel CORS origin, disabled reset/AI defaults and a required strong admin key. All persisted mutations are protected on Render. Dedicated runtime grant template and explicit migration/seed guidance keep owner credentials out of the web service.
- GitHub CI configuration with disposable PostgreSQL, full tests and Docker build; quick start, endpoint/OpenAPI export, six curl scenarios and deployment/security documentation.

## Tests and checks

Final command:

```bash
cd /home/bsen/hlth/cipprojs/cvrg
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run pytest -q
```

**122 passed in 18.07s, no warnings.** All provider calls in automated tests are mocked. DB tests create/drop only generated schemas in the isolated local PostgreSQL instance. TEST_DATABASE_URL is not loaded from .env; without it integration tests skip.

Coverage includes prior rule/approval/version/missing-fact/deadline/SDK/graph behavior, all 32 frontend seeds, uploaded PDF/image validation, request/file/chunked limits, download integrity, correction/resubmission, document and case transition guards, task/message/fact/note actions, invalid/unauthorized requests, complete rollback on failed mutations, append-only audits/reset retention, correlated redacted logs, Render guard/reset settings, active-scope metric consistency, batched reads, six complete API scenarios and evaluation failure denominators.

Local Docker builds succeeded with Python 3.13.18 and locked dependencies; local pytest used Python 3.13.5. The image ran as UID 10001 with no embedded /app/.env. Final startup, /health stage 4, /docs, 38-path OpenAPI and expected /ready=503 without a DB were verified. [Container evidence](stage-4-container-check.json). Render/CI YAML parsed locally; neither remote platform has executed the configuration yet.

## Six demonstrations

`uv run python -m scripts.demonstrate_stage4 --approve-demo-rule` passed against temporary local schemas with explicitly labeled mocks:

1. CASE-001 due in five days with missing income/household proof -> High.
2. CASE-004 adjusted to 25 days with accepted documents -> Low, no documentation-gap flag.
3. Beneficiary message plus separately recorded synthetic income change -> income_changed flag.
4. Uploaded fictional recipe instead of income proof -> Unrelated and human review.
5. Human correction, resubmission/acceptance and follow-up completion -> CASE-001 High to Medium, missing_documents removed.
6. Fictional policy -> supported draft + ambiguous needs_review. Draft had no effect; explicit scripted review of only the exact known sample added enhanced_demo_follow_up after approval. Prior snapshots remained unchanged.

The reviewer is explicitly simulated only in the disposable demo script; ordinary API approvals require an explicit admin-protected reviewer action. [Captured results](stage-4-scenarios.json). [All six curl sequences](archive/scenarios.md).

## Live Jev evaluation

Dataset jev-synthetic-v1 has 10 document examples and 8 follow-up examples. All 18 received real provider results. Results: **17/18 expected labels matched (94.4%)**, document type 10/10, follow-up 7/8; **one Uncertain label**, **six human-review routes**, **zero unevaluated responses**.

The preserved disagreement is route-07: expected Contact beneficiary for an approaching-deadline example, returned No immediate action. Expected labels were not changed to fit the model. Deterministic actions remain available independently of Jev's suggestion. [Full live results](stage-4-evaluation-live.json), [explicit mock results](stage-4-evaluation-mock.json).

This is a tiny hand-labeled fictional sample, not production-level accuracy, representative sampling or an official Medicaid routing standard. Mock results evaluate demo heuristics, not AI. Broader evaluation and stakeholder review are necessary before operational reliance.

## Local HTTP verification and server state

The final PostgreSQL-backed server was started on 127.0.0.1:8004. Health reported stage 4; readiness confirmed all migrations and 32 cases. Dashboard showed 32 active cases, 11 High, 18 due within 30 days and 26 documentation gaps. Demo state preserved 32 cases. A fictional case note was created, its audit entry matched the response request ID, and unauthenticated audit access returned 401. [HTTP evidence](stage-4-http-check.json).

The native verification server and temporary Docker container were **stopped cleanly after checks**, so this stage leaves no new API port occupied. The isolated local PostgreSQL test instance remains available. Older/user-started servers were not stopped.

## Commands to run/review

```bash
uv sync --locked --group dev
JEV_MODE=deterministic_mock OPENAI_MODE=deterministic_mock \
  uv run uvicorn app.main:app --no-access-log --host 127.0.0.1 --port 8004
# In another terminal:
uv run python -m scripts.demonstrate_stage4 --approve-demo-rule
uv run python -m scripts.evaluate_jev
# Explicit live opt-in:
uv run python -m scripts.evaluate_jev --live
```

Open http://127.0.0.1:8004/docs. Full test/scenario scripts need the isolated TEST_DATABASE_URL exported above. Admin/provider keys stay in private server configuration; curl does not read .env itself. [Quick start](archive/QUICK_START.md), [deployment steps](archive/deployment.md), [executable contracts](openapi.json).

## Known limitations and next actions

- Deployment is prepared, not performed. Review the three migrations and runtime grant template, configure the intended Supabase URLs/roles and Render secrets, then explicitly authorize/apply the external deployment. No existing shared database objects were modified during this stage.
- The frontend remains its original localStorage mock. Connecting it requires a separately scoped HTTP adapter and proper user authorization; changing only its base URL is insufficient. Do not embed the shared admin key in its public bundle.
- Synthetic demonstration only: no real PII, official state/federal policy ingestion, coverage probability or eligibility decision. Shared-key actor/reviewer labels are not verified identities. Real data requires privacy/compliance/provider review, authenticated case-scoped access and operational hardening.
- PDF/image processing is bounded but not isolated in a worker sandbox; OCR is unavailable. Larger scale requires hardened processing, rate limits, private object storage, retention and backup/recovery controls. Case/worklist lists remain unpaginated for the 32-case MVP; audit lists are bounded.
- Runtime database-role SQL, Render Blueprint and GitHub workflow were not applied/run against external services. Local Docker tests do not establish cloud networking or Supabase role configuration.
- Scheduled future rule promotion is refused. Rule/citation checks cannot prove complete policy semantic equivalence; human review remains mandatory. No general case-creation endpoint is provided beyond the agreed fixed synthetic seed.
- No API credential is missing for the verified local/live demonstrations; Supabase/Render deployment configuration remains an operator step. This stage read private .env where necessary, never wrote/printed its provider keys, and never copied it into an image.

No fifth implementation stage is assumed. The next step is review and explicit authorization for deployment or frontend integration, if desired.

## Files created

- `app/schemas/mutations.py`
- `app/services/case_mutations.py`
- `app/services/document_uploads.py`
- `app/core/observability.py`
- `app/core/middleware.py`
- `app/api/audit.py`
- `app/data/evaluations/jev_synthetic_v1.json`
- `db/migrations/003_audit_and_case_integrity.sql`
- `db/runtime_grants.example.sql`
- `scripts/demonstrate_stage4.py`
- `scripts/evaluate_jev.py`
- `scripts/export_openapi.py`
- `tests/test_stage4.py`
- `Dockerfile`
- `.dockerignore`
- `render.yaml`
- `.github/workflows/test.yml`
- `QUICK_START.md`
- `docs/deployment.md`
- `docs/scenarios.md`
- `docs/openapi.json`
- `docs/stage-4-evaluation-mock.json`
- `docs/stage-4-evaluation-live.json`
- `docs/stage-4-scenarios.json`
- `docs/stage-4-container-check.json`
- `docs/stage-4-http-check.json`
- `docs/stage-4-results.md`

## Files modified

- `app/api/cases.py`
- `app/api/followups.py`
- `app/api/beneficiary.py`
- `app/api/documents.py`
- `app/api/system.py`
- `app/api/rules.py`
- `app/main.py`
- `app/core/config.py`
- `app/core/security.py`
- `app/db/seed.py`
- `app/services/case_assessment.py`
- `app/services/dashboard.py`
- `app/schemas/system.py`
- `app/schemas/cases.py`
- `scripts/migrate_database.py`
- `scripts/seed_database.py`
- `tests/test_scaffold.py`
- `pyproject.toml`
- `uv.lock`
- `.env.example`
- `README.md`
- `docs/api-contracts.md`
- `docs/architecture.md`

No frontend, RiskSignal, real shared database or external account changes were made.
