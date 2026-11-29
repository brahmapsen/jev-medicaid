# Stage 1 architecture and frontend inspection

Backend: `/home/bsen/hlth/cipprojs/cvrg`. Frontend: sibling `cvrgweb`, unchanged.
Stage 1 established this design. Stage 3 now adds verified SDK adapters, both LangGraph workflows, policy ingestion/review/versioning and typed classifications. Stage 4 features remain planned.
Business modules contain explicit deferred-implementation docstrings, not working services.

## Inspected frontend sources

- `src/types/domain.ts`: all case, document, task, activity, message, and dashboard interfaces.
- `src/lib/api/{contracts,index,mock-service}.ts`: proposed service methods, singleton mock binding, mutation guards, filtering and dashboard calculations.
- `src/lib/mock/{seed,priority,validation}.ts`: 32 synthetic cases, priority algorithm, accepted statuses, input limits.
- `src/lib/storage/repository.ts`, `src/hooks/use-coverage.tsx`: localStorage persistence and reactive whole-state subscription.
- `src/features/care-worker/*`, `src/features/beneficiary/*`, and app route listing: dashboard, worklist, directory, case detail/actions, activity, tasks, beneficiary checklist, messages and static help.
- `src/lib/utils/dates.ts`: UTC date-only arithmetic.

## Findings and compatibility

The Next.js frontend is a standalone mock. `apiConfig.mode` is hardcoded to `mock`; `index.ts` constructs `MockCoverageService`. Components read `state.cases` and derive summaries locally. Setting NEXT_PUBLIC_API_BASE_URL does not enable HTTP. A future frontend phase must implement CoverageService over HTTP, refresh subscribed snapshots after mutations, and move worklist/dashboard reads to server projections. Backend implementation will not modify the frontend.

Preserve `CASE-001`–`CASE-032`, `DEMO-1001`–`DEMO-1032`, all fictional names, checklist IDs, status labels and per-case seed offsets. The seed uses a reference date, not fixed historical deadlines. Backend default demo reference date will be 2026-11-04, configurable during seeding; persist it and return it with calculations. Repeated reset with the same date must produce identical data. Preserve first-five beneficiary selection as browser state, rather than a shared server-side selection.

The frontend has no income, household, jurisdiction, or outreach fact model. Add explicitly synthetic fields, with unknown facts represented as null. Preserve existing seeds and use explicit scenario fixtures for the requested 25-day complete-documents and income-change demonstrations rather than altering CASE-002 (18 days, missing residency proof). Frontend uploads currently store metadata only; real demo uploads must be separately labeled and server-validated.

## Application boundaries and persistence plan

FastAPI routers -> Pydantic contracts -> services/workflows -> per-request SQLAlchemy 2 session -> PostgreSQL in the existing shared Supabase database. Deploy the API separately to Render. Use psycopg 3, matching the driver already used by RiskSignal. SQLite is no longer a deployment or test target. Use synchronous services and LangGraph execution; no worker infrastructure. Dependency sessions commit atomic case mutations together with audit entries.

### Reference implementation inspected

`../risk/render.yaml` deploys a Docker web service with /health. `../risk/api/alert_repository.py` uses server-side DATABASE_URL with psycopg. `../risk/db/migrations/001_care_alerts_postgres.sql` adds care_alerts and references existing patient_check_ins. `../risk/scripts/migrate_database.py` applies SQL migrations. These files were read only; no credentials were accessed and no database was contacted. Reuse the hosting/connection conventions, without executing RiskSignal migrations or coupling synthetic renewal cases to clinical patient tables.

### Small additive schema

Plan a dedicated, non-exposed `coveragesignal` schema in the same database, with explicitly qualified table references. Initial target is six application tables:

- `cases`: indexed IDs, beneficiary ID/name, deadline, status, caseworker and priority; structured JSONB for synthetic household/income facts, document requirements/submissions/requests and outreach. JSONB child collections preserve frontend IDs and are Pydantic-validated; lock the case row during mutation to prevent lost updates.
- `follow_up_tasks`: case FK, title, due date, status and completion fields, indexed for worklist metrics.
- `case_events`: case FK, event kind, actor, timestamp and structured payload for messages, activity and append-only audit events; indexed by case/kind/time. Approval events can reference rules in payload with nullable case FK. Do not rewrite audit records on demo reset.
- `policy_documents`: fictional source metadata and page-preserving extracted text in JSONB; bounded original file storage initially PostgreSQL bytea, avoiding dependence on Render local disk. Revisit Supabase Storage if volume grows.
- `rule_versions`: logical ID plus immutable version, approval state, effective date, jurisdiction/program, declarative JSONB condition and source passage/page references. Enforce one active approved version per logical rule and retain history.
- `assessments`: case FK, reference date, evaluated timestamp, facts/rule snapshots, classifications, workflow trace and deterministic outcome in JSONB.

Persist demo reference date and seed version with each seeded case batch; enforce batch consistency transactionally. No extra beneficiary/clinical tables are required for the MVP. Extract JSONB collections into tables later if query volume or integrity requirements justify it. Scalar indexes support case filtering; shared services derive document gaps and priorities consistently.

Use versioned additive migrations scoped to this schema, separate from the RiskSignal migration ledger. Never run metadata.drop_all, database-wide truncate, or reset public tables. Reset only CoverageSignal's known synthetic dataset and related mutable rows; preserve rule history and audit records. Review generated SQL before applying it. No existing table/schema is modified and no cross-application FK is planned. Runtime credentials should be limited to this schema; migration credentials are separate. Revoke anon/authenticated access to the new schema and do not add it to Supabase exposed schemas. Application authentication remains required for public administrative operations.

### Render and Supabase connections

Render will run a stateless Docker service, following the RiskSignal layout, binding `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, with /health for liveness and a later separate DB readiness check. Set DATABASE_URL and AI/admin secrets through Render environment secrets; do not commit values or provision another database. No deployment is performed in Stage 1; Dockerfile/render.yaml arrive in Stage 4.

Use Supabase session pooling for a long-running API where IPv4 is needed; direct connections are suitable if network reachability permits. Copy actual credentials/endpoints from Supabase Connect rather than assuming hostnames. Require TLS. Start with a small bounded SQLAlchemy pool (for example 2 connections, zero overflow per worker, pre-ping), then size against the shared RiskSignal connection budget. Prefer direct migration connections; session pooling is an alternative where direct networking is unavailable. Transaction pooling is not the default: prepared statements/session semantics need explicit compatibility configuration if adopted.

Stage 2 integration tests must run against an isolated PostgreSQL test database/schema with a dedicated TEST_DATABASE_URL, never reset the shared Supabase database. Paid AI calls remain mocked. Local PostgreSQL or a disposable container can supply the test database; no SQLite compatibility substitute. Seed/reset and migrations remain explicit commands, never startup side effects.

## Rules, AI, and approval plan

Safe JSON conditions use allowlisted fact names and operators eq/ne/lt/lte/gt/gte/in/missing/days_until; compound all/any groups have explicit three-valued semantics. Missing unknown facts produce insufficient_data; `missing` explicitly tests absence. For all: any false -> not_matched, otherwise unknown -> insufficient_data. For any: any true -> matched, otherwise unknown -> insufficient_data. days_until uses date-only difference to persisted referenceDate, with comparator and threshold explicitly represented. Unsupported operators or incompatible types fail schema validation; never eval expressions.

Illustrative versioned workflow rules cover deadlines, missing requirements, changed income/household, conflicts, unanswered outreach, and overdue incomplete renewals. Require explicit outreach timestamps and configurable response interval, never infer no response from an empty list. Only approved, effective, jurisdiction/program-matching versions run. New approvals supersede the prior active version transactionally; historical assessments retain previous versions. Candidates keep exact quoted passages and pages/sections. Ambiguous/unsupported candidates are needs_review and cannot activate until corrected, validated and explicitly approved by a human.

Frontend baseline priority is transparent: submitted-to-agency/outcome-recorded cases are Low; otherwise High if overdue, <=7 days with missing docs or pending follow-ups, or <=14 days with both; Medium if <=14 days, <=30 days with either, or >=2 missing docs; otherwise Low. The rules engine will expose matched rules separately and version any extension for changed/conflicting information. No coverage-loss probability is computed.

Case graph: load_case -> evaluate_approved_rules -> classify_evidence_with_jev -> generate_recommended_actions -> save_assessment. Policy graph: extract_document_text -> extract_candidate_rules -> validate_schema -> queue_for_human_review. AI cannot overwrite deterministic results. Explanations must reference stored evidence and matched rules; otherwise use deterministic explanations. Jev result envelopes distinguish evaluated, not_evaluated and deterministic_mock, with nullable confidence/probabilities, model ID, UTC timestamp, human-review flag and failure reason. Confidence/uncertain results route to human review. Stage 3 must inspect the actual typesafe-sdk API before coding; no guessed calls or Stage 1 provider dependencies.

## Shared metric definitions

Outstanding requirements have status Required, Requested or Needs Correction; Submitted/Under Review are pending review, not missing. Active cases exclude Outcome recorded. `active/high/dueSoon/missing/awaiting/distribution` preserve frontend definitions over active cases; dueSoon is inclusive 0..30 days, excluding overdue. Add totalRenewalCases (all), casesRequiringAttention (active High), dueWithin7Days (active 0..7), dueWithin30Days (same as dueSoon), casesWithMissingDocuments (same as missing), outstandingFollowUpTasks (Pending tasks on active cases), referenceDate and priorityPolicyVersion. Dashboard and worklist use one projection service. Document unknown/missing evidence separately from absent uploads.

## Safeguards and stage boundaries

Stage 1 rejects DEMO_MODE=false at startup. Stage 2 now mounts the core routes listed in README and introduces fail-closed X-Admin-Key checks for reset; Stage 3/4 use the same guard for approval/rejection/versioning and restrict deployment configuration. Empty keys disable privileged actions. CORS is an allowlist, not authorization. Future uploads: 5 MiB cap, PDF/PNG/JPEG case evidence, PDF/UTF-8 text policy documents, extension/MIME/signature validation, randomized storage names outside public assets, bounded PDF processing. All input and provider payloads must remain fictional. Keep keys server-side and avoid logging document contents or credentials.

Real-data use requires authentication, role/case-scoped authorization, verified consent and provider data agreements, privacy/compliance assessment, encryption, retention/deletion policies, operational monitoring, backup/restore, hardened uploads, and deployment security review. No official eligibility approval, denial or termination exists.

Stage 2: database, deterministic seed/reset, rules, persisted assessments and core read/dashboard/worklist endpoints, tested without AI. Stage 3: real verified Jev adapter, LangGraph graphs and structured policy extraction with independent/integrated demos. Stage 4: remaining mutations/portal endpoints, completed audit coverage, broad tests, evaluation dataset, six curl scenarios and deployment configuration. Each stage requires explicit user approval before the next.

References: [FastAPI modular routers](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [CORS](https://fastapi.tiangolo.com/tutorial/cors/), [Supabase connections](https://supabase.com/docs/guides/database/connecting-to-postgres), [Render FastAPI](https://render.com/docs/deploy-fastapi).

## Stage 3 implementation notes

The six-table design remains intact. Migration 002 adds JSONB policy workflow metadata; candidate rules stay in rule_versions, classifications/audits in case_events, case evidence descriptions in validated private case JSON, and workflow snapshots in assessments/policy metadata. No new external infrastructure or shared-database changes were introduced. RuleResult adds an optional ruleName for grounded wording; historical snapshots remain compatible.

Policy extraction is LangChain ChatOpenAI.with_structured_output(CandidateBatch, method=json_schema, strict=True), followed by independent declarative-rule and source validation. Provider proposals are never executable policy until explicitly approved. Unsupported or ambiguous candidates remain needs_review, including null visible effective dates; a storage-only scalar placeholder for those unapprovable rows is never exposed as a real source date or evaluated. Source metadata is rechecked during approval. Future effective versions cannot replace current versions in this MVP.

Jev calls use the actual installed typesafe-sdk 0.7.5 TypeSafeClient.system_one/Choice API. Confidence and probability distributions are preserved only when actually returned and valid. The installed SDK rejects null Choice confidence; such invalid responses return not_evaluated. Model-selected explanation citations are rendered from known rule names, versions and facts, avoiding unsupported free-form factual claims. AI operational suggestions remain separate from deterministic recommended actions and priority.

Default provider modes are disabled. Deterministic mocks require explicit configuration; live keys alone do not enable requests. Paid-call endpoints require the administrative guard. The user's Stage 3 review selection uses mocks, so real provider account/model compatibility and model accuracy remain unverified.

## Stage 4 completion

Remaining frontend-compatible mutations, file handling, portal reads/messages and audit reads are implemented. Case documents use existing case_events records (document_upload kind) with bounded binary payloads encoded in JSONB; current evidence references point to those immutable upload versions. Public case projections exclude binary data. No seventh application table or external storage service was needed. Corrected/resubmitted originals remain until the explicit scoped reset.

Migration 003 adds case/task integrity constraints, composite query indexes and an audit immutability trigger. SQL migration files execute as complete psycopg statements so dollar-quoted functions stay intact; transaction/checksum/advisory-lock semantics remain. Runtime grants are separately reviewable and restrict event/audit rewrites. Five batched queries build the 32-case worklist/dashboard projection.

Pure ASGI middleware bounds request bodies (including chunked uploads), generates request IDs, emits content-free structured request logs and sets no-store/nosniff headers. All write endpoints are admin-protected on Render; read-only demo data remains synthetic. Shared-key labels are not production identities. Runtime/migration role separation and explicit migration/seed commands protect the shared Supabase database.

The Docker image/Render Blueprint/CI workflow are prepared for a dedicated cvrg repository root. Render health checks readiness, starts on its assigned PORT, disables reset and AI by default, and requires a strong admin key/database configuration. No deployment or shared-database changes have occurred. Production authentication, privacy/compliance, processing isolation and frontend integration remain separate work.
