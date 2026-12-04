# Render + existing Supabase deployment preparation

Configuration is provided and locally verified; no deployment or Supabase migration was performed. `risk` remains unchanged. CoverageSignal uses six application tables plus a migration ledger, a trigger function and indexes, all in the private `coveragesignal` schema. It does not reference or alter RiskSignal tables.

## 1. Review database changes

Review all three numbered files under `db/migrations`. Migration 003 adds constraints, query indexes and a trigger preventing UPDATE/DELETE of audit records. Audit records survive demo reset. Migration execution is transactional, advisory-locked and checksummed. Applied files must not be edited; create a new migration for future changes. The runner executes complete SQL files, preserving dollar-quoted PostgreSQL functions.

Use a migration-owner connection to the **existing** Supabase database. Copy the actual URI from Supabase Connect; use a direct connection if reachable, or session pooling where IPv4 is required. URL-encode credentials, enable TLS (`sslmode=require` or stronger), and keep the schema out of Supabase's exposed Data API schemas. Do not change public/auth/risk schema permissions.

Set a private operator `.env`:

```ini
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require
MIGRATION_DATABASE_URL=postgresql+psycopg://MIGRATION_USER:PASSWORD@HOST:5432/postgres?sslmode=require
DB_SCHEMA=coveragesignal
DEMO_MODE=true
ADMIN_API_KEY=YOUR_STRONG_RANDOM_SECRET_AT_LEAST_32_CHARACTERS
DEMO_REFERENCE_DATE=2026-11-04
```

The example contains placeholders, not real credentials. Never commit it, print the actual URL, or copy these credentials into the frontend. `DATABASE_URL` accepts postgres:// or postgresql:// and normalizes to psycopg 3. Remote connections without TLS are refused. Runtime pools are bounded at two connections per process with zero overflow; include RiskSignal's pool usage when sizing the shared database.

After reviewing SQL and selecting the intended database, the operator runs:

```bash
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
```

Seeding uses MIGRATION_DATABASE_URL when supplied and refuses an already populated case set unless `--reset` is explicitly requested. Migration/seed commands are never run by app startup, Docker CMD, Render deployment hooks or CI against Supabase. A backup/restore plan and shared-database change review remain operator responsibilities.

## 2. Separate runtime privileges

Create a dedicated LOGIN role using your database administration tool and set its password privately. Review/apply `db/runtime_grants.example.sql`, which grants privileges only in the CoverageSignal schema. The runtime role may read/update cases, create/update tasks, insert events/policies/assessments and review rule versions. It cannot migrate, reset data, rewrite events/audits, alter policy sources or delete assessment history. No global/public permission revocations are performed by the grants file.

Keep migration credentials in your operator environment. Render only needs the runtime DATABASE_URL. Do not use an unrestricted shared RiskSignal role merely for convenience. The trigger is an additional audit safeguard; owners/migration administrators can still alter database objects, so separate those credentials operationally.

## 3. Deploy the prepared service

`Dockerfile` uses Python 3.13, pinned uv 0.9.5, locked runtime dependencies, a non-root UID, and `0.0.0.0:$PORT`. Uvicorn access logs are disabled in the image; structured request logs retain IDs/status/routes without raw query strings. `.env`, tests and response artifacts are excluded from the image. Original case uploads are stored in PostgreSQL event payloads, not Render's ephemeral disk. For larger volumes, migrate binary objects to private object storage with explicit retention and access controls.

`render.yaml` assumes the **cvrg folder is the repository/service root**. If using a monorepo, configure that folder as the service root and adjust Blueprint paths accordingly; do not point it at `risk`. The GitHub workflow makes the same dedicated-repo-root assumption.

Before creating the Render service, migrations and the 32-case seed must exist. The Blueprint health check is `/ready`, which returns 503 until the database is available, all migration versions are applied and the seed count is 32. `/health` is process liveness only.

Required Render secrets:

- DATABASE_URL: dedicated Supabase runtime role, TLS enabled.
- ADMIN_API_KEY: at least 32 random characters. Render mode refuses startup without it or a database URL.

Blueprint defaults:

- APP_ENVIRONMENT=render, DEMO_MODE=true; real-data mode is unsupported.
- ENABLE_DEMO_RESET=false; the public deployment does not offer a reset capability.
- CORS_ORIGINS allows `https://cvrgweb.vercel.app` only; add exact trusted origins deliberately.
- JEV_MODE=disabled and OPENAI_MODE=disabled. Provider keys are optional while disabled. Add keys server-side and explicitly select live or deterministic_mock when ready.
- All persisted mutations are admin-protected on Render, including deterministic assessments. Classification, file download/upload and rule review/versioning always require the admin key. Read-only synthetic endpoints remain public. CORS is not authentication.

The frontend is still a localStorage mock and is unchanged. Deploying this backend will not connect it automatically. A separate HTTP adapter/subscription update is needed. Do not embed the shared admin key in a public frontend bundle; real user flows require authenticated, case-scoped backend authorization.

No pre-deploy migration command is configured, keeping schema-owner credentials out of the web service. `autoDeployTrigger: checksPass` can use the provided GitHub test workflow after the repository is configured.

## 4. Local image verification

```bash
docker build -t coveragesignal-api:stage4 .
# Liveness-only smoke test, with no database/provider credentials:
docker run --rm --name cvrg-smoke -p 127.0.0.1:18004:10000 coveragesignal-api:stage4
```

In another terminal, `/health` returns stage 4 and `/ready` correctly returns 503 without a DB. Ctrl+C stops the foreground container. A full database integration run is covered separately by pytest against disposable PostgreSQL. Local container checks confirmed UID 10001, no embedded `.env`, /docs and OpenAPI access. No images were pushed to a registry.

## Before real Medicaid data

This remains a demonstration, not an eligibility service. Additional work includes verified authentication/roles, case-scoped authorization, privacy/compliance and AI-provider agreement review, encrypted object storage and backup, retention/deletion, monitoring and rate limits, hardened/isolated document processing, incident response and recovery testing. Shared-key reviewer labels are not verified identities. Explicit fictional confirmation is not PII detection. No automatic coverage approval, denial or termination exists.

Primary references: [Render Blueprint spec](https://render.com/docs/blueprint-spec), [Render deploy lifecycle](https://render.com/docs/deploys), [Supabase roles](https://supabase.com/docs/guides/database/postgres/roles), [Supabase custom schemas](https://supabase.com/docs/guides/api/using-custom-schemas). The custom schema remains unexposed; do not apply examples that grant browser roles access.
