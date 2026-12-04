# PostgreSQL strategy

## Existing baseline

SQLAlchemy and psycopg already support PostgreSQL. Session creation configures a two-connection pool, zero overflow, connection pre-ping, short connect timeout, REPEATABLE READ, and schema translation. Request dependencies commit or roll back. Existing migrations and synthetic seeding run explicitly. The synchronous case assessment holds a case row lock across graph execution, including provider calls. [Session setup](../../../../app/db/session.py) · [Case graph](../../../../app/workflows/case_graph.py) · [Migrations](../../../../db/migrations)

## Additive integration

1. Keep local PostgreSQL and an isolated CI PostgreSQL instance. Use `DATABASE_URL` and `DB_SCHEMA` for business data. Configure a separate saver connection/pool against the same database, with an explicit checkpoint migration and graph version. Pin and test the chosen LangGraph PostgreSQL saver before rollout.
2. Introduce a session registry, owned case/thread mapping, command and effect ledger, and indexed per-session event sequence. Keep legacy cases and historical assessment data intact. Add constraints and composite owner references for new records. Seed read-only notice and receipt fixtures explicitly and version them.
3. Issue an opaque, high-entropy visitor token via the Next server and keep its digest and expiry server-side. Use a secure HttpOnly same-site cookie in the browser. Verify ownership on every operation, including status, event polling, checkpoint resume and reset. Authorize checkpoint access through the owned thread mapping. Use separate migration/runtime credentials. Consider RLS as defense in depth if tested with a restricted role and transaction-local session context.
4. Use short SQL transactions, optimistic revisions and a thread execution lease. Commit approvals, task updates and timeline effects atomically in the business store. Reconcile these through the command ledger when checkpoint and business commits diverge. Test concurrent resumes, worker/process restarts and connection loss.
5. Implement session-local reset by revoking the prior session and issuing an empty one. Expire and clean up old owned rows and checkpoints in a bounded maintenance job. Keep the legacy shared reset disabled on public deployments.

## Cloud connection

Use a dedicated Supabase database environment for the demo and a separate development or staging environment. Validate server-side TLS and reachability from the actual Render runtime. Prefer a direct connection where network support permits, or the Supabase session pooler for IPv4. Test both SQLAlchemy and checkpoint saver paths before rollout. Transaction pooler mode has prepared statement restrictions and requires a separately validated client and transaction configuration. Size the combined pools for web processes, saver and administration below the database limits. [Supabase connection modes](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Pooling and limits](https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits)

Run migrations once with a dedicated role before compatible app rollout. Readiness should confirm required schema and fixture versions. Test fresh install, migration over existing demo schema, least-privilege access, and cross-session read/write/resume/reset denial. No SQLite is required.
