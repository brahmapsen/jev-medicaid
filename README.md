# CoverageSignal AI — FastAPI demo backend
Code lives in `/home/bsen/hlth/cipprojs/cvrg`. The frontend in `../cvrgweb` 

This is a functioning **synthetic-data MVP**, not an authorized Medicaid eligibility service. Rules are illustrative workflow rules. It never 
approves, denies or terminates coverage and does not calculate coverage-loss probabilities.


Policy-grounded synthetic benchmark artifacts are documented in [the Maryland dataset instructions](datasets/maryland_magi_adults/README.md), with the separate [caseworker priority rubric](rubric.md). This offline dataset is separate from the API’s fictional demo seed; no benchmark provider integration is implemented.

## Start here

[QUICK_START.md](QUICK_START.md) has local run/test commands. [Deployment preparation](docs/deployment.md) covers the existing shared Supabase database and Render. [Six curl scenarios](docs/scenarios.md) demonstrate the complete workflow. [Stage 4 results](docs/stage-4-results.md) lists files, tests, measured evaluation results and limitations.

```bash
cd /home/bsen/hlth/cipprojs/cvrg
uv sync --locked --group dev
JEV_MODE=deterministic_mock OPENAI_MODE=deterministic_mock \
  uv run uvicorn app.main:app --no-access-log --host 127.0.0.1 --port 8001
```

Open **http://127.0.0.1:8001/docs**. `/health` reports stage 4; `/ready` verifies migrations and the 32-case seed. Run the server in your own terminal and stop it with Ctrl+C. Verification servers/containers started during Stage 4 are stopped after checks; port 8004 is not deliberately left occupied. Restart any old server process to load new code or `.env` changes.

The private `.env` contains local demo settings and server-side keys. Never commit it. Keys alone do not enable live requests: JEV_MODE/OPENAI_MODE are explicit disabled/live/deterministic_mock switches. Mock mode is always labeled; provider errors return not_evaluated/failed and never silently become AI predictions.

## Database setup

PostgreSQL only, with SQLAlchemy 2 and psycopg 3. Use `coveragesignal` in the existing Supabase database later; six application tables, a migration ledger and scoped trigger/indexes are isolated from RiskSignal. Remote URLs require TLS. DATABASE_URL accepts postgres://, postgresql:// and postgresql+psycopg://. Optional MIGRATION_DATABASE_URL separates schema-owner from runtime access.

For a new environment, copy `.env.example` to private `.env`, set the DB URLs and a strong ADMIN_API_KEY, then review/apply:

```bash
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
# Explicit local reset of only the known 32 synthetic cases:
uv run python -m scripts.seed_database --reset
```

Migrations/seed are never startup or deployment side effects. Seed/reset scripts use migration credentials when supplied. Reset checks known IDs/seed version, removes only mutable synthetic data and retains audit records and rule/policy history. Render's reset endpoint is disabled by configuration. Migration checksums prevent editing already applied SQL; add a new numbered migration instead.

The isolated local PostgreSQL instance used for development stores data at `/tmp/cvrg-stage2-pg`, socket `/tmp/cvrg-stage2-socket`, port 55439. It uses local Linux peer authentication, with TCP disabled. It is separate from `bps_database`; /tmp storage is temporary. Restart it if needed:

```bash
/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/cvrg-stage2-pg \
  -l /tmp/cvrg-stage2-pg/server.log \
  -o "-h '' -k /tmp/cvrg-stage2-socket -p 55439" start
```

The ordinary API uses local `coveragesignal_demo`; tests use generated schemas in the isolated `postgres` database. Supabase has not been contacted by these migrations/tests.

## Tests and demonstrations

```bash
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run pytest -q
uv run python -m scripts.demonstrate_stage4 --approve-demo-rule
```

Integration tests deliberately ignore `.env` for test connections, clear ambient provider configuration, create randomly named disposable schemas and drop only those schemas. Without TEST_DATABASE_URL, DB tests skip: that is not full verification. Do not use a shared production database as TEST_DATABASE_URL. No automated test needs paid AI calls.

The six-scenario script exercises real endpoint handlers with explicit mocks and a simulated reviewer only for the exact known fictional policy, in its own temporary local schema. The ordinary API still requires an explicit reviewer action. [Captured scenario results](docs/stage-4-scenarios.json).

SDK/live component tools remain available:

```bash
uv run python -m scripts.inspect_ai_sdks
uv run python -m scripts.demonstrate_stage3 --component jev
uv run python -m scripts.demonstrate_stage3 --component policy
uv run python -m scripts.demonstrate_stage3 --component all --live --approve-demo-rule
```

`--live` opts into real provider calls using private keys and can incur usage charges. Live Stage 3 verified Jev and OpenAI independently and together on fictional samples. It did not download official policy. [Live verification](docs/stage-3-live-results.md).

## Jev evaluation

```bash
uv run python -m scripts.evaluate_jev --output docs/stage-4-evaluation-mock.json
uv run python -m scripts.evaluate_jev --live --output docs/stage-4-evaluation-live.json
```

The hand-labeled dataset contains 10 document examples and 8 operational-routing examples. The live run matched **17/18 labels (94.4%)**: document types 10/10, follow-up 7/8; one Uncertain label, six human-review routes, zero unevaluated responses. The routing disagreement is preserved: an approaching-deadline example expected Contact beneficiary, while Jev returned No immediate action. Deterministic rule actions remain intact despite a classifier disagreement. [Complete measured results](docs/stage-4-evaluation-live.json).

This tiny synthetic sample does not establish production accuracy or represent real beneficiaries. Expected routing labels are illustrative judgments. Mock accuracy measures demo heuristics, not Jev. Reports separate coverage, accuracy across all examples, accuracy on evaluated examples, uncertainty, review routing and disagreements; failures are never omitted to inflate accuracy.

## API inventory

All business routes are under `/api/v1`; OpenAPI is `/docs` and [docs/openapi.json](docs/openapi.json). JSON uses camelCase, dates YYYY-MM-DD and UTC timestamps. Responses use Pydantic schemas; optional frontend fields are omitted when absent. The 32 canonical cases preserve frontend identities, deadline offsets, statuses, checklists, tasks, messages and baseline priority reasons, verified against a golden fixture.

| Area | Endpoints |
|---|---|
| System | GET `/health`, GET `/ready`, GET `/demo/status`, GET `/demo/state`, POST `/demo/reset` |
| Cases | GET `/cases`, GET `/cases/{case_id}`, GET case `/documents`, `/activity`, `/assessments`; POST case `/assess` |
| Work | GET `/dashboard/summary`, `/worklist`, `/follow-ups`; POST `/follow-ups`; PATCH `/follow-ups/{task_id}` |
| Case actions | POST case `/notes`, `/reviews`, `/document-requests`; PATCH case `/status`, `/facts` |
| Documents | POST case `/documents`; PATCH case `/documents/{requirement_id}/review`; POST `/documents/{document_id}/classify`; GET document `/content` |
| Classification | POST `/classifications` for typed document/follow-up/evidence tasks |
| Policies/rules | POST `/policies/upload`; GET `/policies`, `/policies/{policy_id}`, `/rules`, `/rules/{rule_id}`; POST rule `/approve`, `/reject`, `/versions`; POST `/rules/evaluate` |
| Portal | GET `/beneficiary/{case_id}/renewal`, GET/POST beneficiary `/messages` |
| Directory/activity/audit | GET `/beneficiaries/{beneficiary_id}/case`, `/activity`, `/audit` |

Case/worklist filters: search, priority, status, missingOnly, assignedCaseworker, followUpStatus, dueFrom, dueTo, activeOnly and sort=priority|due-asc|due-desc. Follow-up filters: caseId, status, dueOnOrBefore, activeOnly. Dashboard metrics use active cases (exclude Outcome recorded); `activeOnly=true` makes worklist/task queries use that same scope. Date windows include today, exclude overdue cases and use the persisted reference date. Worklist/dashboard projections use five batched queries rather than per-case round trips.

X-Admin-Key protects all mutation routes except local disabled/mock case assessments; on Render, those assessments also require it. File downloads and audit reads are protected. Keys stay server-side; read-only endpoints contain only synthetic records. Swagger exposes the header input for protected actions. Curl does not load `.env`; export the key privately before using curl. General user identities/authorization are not implemented, and an admin-supplied actor/reviewer label is not a verified identity.

Useful errors: 401 missing/invalid admin key, 403 disabled admin/reset capability, 404 missing resource/file, 409 invalid state/stale version/concurrent write, 413 size limit, 415 unsupported type, 422 validation, 503 unconfigured/unavailable DB or failed readiness. Errors do not expose DSNs, credentials or raw provider messages. Responses include X-Request-ID for audit/log correlation.

## Workflow, rules and audit behavior

Case graph: load_case -> evaluate_approved_rules -> classify_evidence_with_jev -> generate_recommended_actions -> save_assessment. Policy graph: extract_document_text -> extract_candidate_rules -> validate_schema -> queue_for_human_review. Structured snapshots, source passages, rule versions and provider provenance persist. AI cannot overwrite deterministic risk flags, priority or rule actions; AI operational suggestions are separate.

Rules use allowlisted JSON operators eq/ne/lt/lte/gt/gte/in/missing/days_until and bounded all/any trees, never eval. Missing facts produce insufficient_data. Only approved, effective, program/jurisdiction-matching versions execute. OpenAI candidates need literal source citations/dates, supported grammar and grounded thresholds. An inclusive upcoming deadline must have both >=0 and <=N bounds. Valid extraction is still only draft; unsupported/ambiguous candidates need review. Approval/rejection/versioning are explicit and audited. Future scheduled promotion is refused; historical assessments remain unchanged.

Grounded explanations use model-selected verified rule/fact citations and application-rendered text. Unverifiable plans and provider failures retain deterministic explanations. Priority thresholds are transparent and versioned in `app/data/priority_policy.json`; change the version when changing thresholds.

Uploads require explicit fictional confirmation, matching extension/MIME/signature, bounded size and parsing limits. Case PDFs/PNG/JPEG are stored in PostgreSQL event payloads with hashes; bytes never enter normal case responses, logs or audit payloads. PDF text is extracted; images/scanned pages require human review because OCR is not implemented. Uploaded evidence is Submitted until human acceptance; classification cannot accept it. Corrected/resubmitted file versions remain stored until a scoped demo reset.

Status transitions preserve frontend guards: unresolved requirements block advancement, agency submission requires accepted documents, and Outcome recorded requires a prior agency submission. Facts/documents require reopening terminal/submitted cases before editing. Operational notes, tasks and messages remain available for follow-up.

Audit records cover uploads/downloads, document requests/reviews, facts/status/notes/reviews, tasks/messages, classifications/assessments, seed/reset and rule/policy operations. They retain IDs, actors, timestamps, request IDs and relevant before/after data. Database triggers reject audit UPDATE/DELETE; reset retains audits. Structured request logs exclude bodies, query strings, credentials and file bytes. Privileged schema owners can still change database objects; separate runtime and migration credentials.

## Deployment and remaining limitations

[Dockerfile](Dockerfile), [render.yaml](render.yaml), the GitHub test workflow and [runtime grant template](db/runtime_grants.example.sql) are prepared. The image was built and smoke-tested as UID 10001 with no embedded `.env`. `/ready` correctly fails without a DB. Full database behavior is tested separately against PostgreSQL. Render and GitHub workflows have not been executed remotely; no registry push/deployment occurred.

Use [deployment.md](docs/deployment.md) for the reviewed Supabase migration/seed/grant steps and Render secrets. The Blueprint disables reset and AI by default, requires a strong admin key in Render mode, uses the existing Supabase database, and never auto-migrates on startup. Binary storage is suitable for this small demo; larger volumes need private object storage, retention and processing isolation.

The frontend still uses localStorage and needs a separately scoped HTTP adapter/authentication flow; changing its base URL alone does not connect it. Backend source is complete for the agreed staged MVP, but deployment, frontend integration and production readiness are separate work. Before real Medicaid data: add verified authentication and case-scoped roles, privacy/compliance and provider-agreement review, encryption/retention/deletion, monitoring/rate limits, hardened/isolated PDF processing, backup/recovery and operational security testing. Explicit fictional confirmation is not a PII detector.

Historical reports: [Stage 1](docs/stage-1-results.md), [Stage 2](docs/stage-2-results.md), [Stage 3](docs/stage-3-results.md). Current [architecture](docs/architecture.md), [API mapping](docs/api-contracts.md), [Stage 4 report](docs/stage-4-results.md).

## Maryland benchmark Stage 2: Jev priority classifier

See [priority classifier setup, schema and run instructions](docs/priority-classifier.md). The narrative-only runner is separate from the existing API demo and writes predictions outside the dataset. Live runs default to three cases; larger runs require explicit user approval. The full 200-case batch has not been run.

## Maryland benchmark Stage 3: paired evaluation

[Evaluation instructions and limitations](evaluation/README.md) describe frozen template-disjoint splits, the OpenAI/LangChain baseline, all requested metrics, error analysis and the cost-approval gate. The approved live comparison is complete: the root evaluation report contains actual results on 40 paired cases. Earlier mock validation and development smoke results are preserved separately. Agreement is against provisional synthetic labels, with contamination and scope limitations; all cases were routed to human review.
