# Deployment strategy

```mermaid
flowchart LR
    B[Visitor browser] --> V[Vercel Next.js server]
    V --> R[Render FastAPI demo API]
    R --> P[(Supabase PostgreSQL)]
    R --> M[Jev and optional OpenAI]
    C[GitHub Actions] --> V
    C --> R
```

| Layer | Setup |
|---|---|
| Render | Build the existing locked nonroot image. Retain `APP_ENVIRONMENT`, `DEMO_MODE`, `ENABLE_DEMO_RESET=false`, `DATABASE_URL`, `DB_SCHEMA`, `ADMIN_API_KEY` and provider mode controls. Keep provider credentials server-side as secrets. Add checkpoint configuration and versioned runtime assets explicitly. The current image copies `app`, `db` and `scripts`, so root benchmark files cannot serve as runtime dependencies in that image. [Render blueprint](../../render.yaml) · [Dockerfile](../../../../Dockerfile) |
| Vercel | Set environment-specific server-only backend origin, with preview targeting staging. Browser uses same-origin API calls. Keep session cookie scope and origin checks explicit and check CSRF on mutations. Restrict backend CORS to required origins for any direct browser use. Keep administrative credentials outside the browser and public proxy. [Vercel environments](https://vercel.com/docs/environment-variables) |
| Supabase | Isolate environment and role, provision migrations and seed through an explicit release step, and confirm TLS, grants, backup and recovery behavior. Keep `/health` focused on process health and extend `/ready` to check business/checkpoint schema and fixture compatibility without model calls. [Render health checks](https://render.com/docs/health-checks) |

Public ingress should expose only session-scoped demo functionality. Gate legacy broad reads and administrative operations before launch. Allow synthetic fixtures only, block arbitrarily uploaded files and free text in the public flow, and cap sessions, concurrent runs, retry budgets and provider spend. Start with deterministic mock mode. Enable provider use only after budget, isolation and model-quality checks. Log structured run IDs, release, durations, error classes, routing and token/cost estimates. Keep secrets, cookies and raw model inputs out of general logs. Monitor readiness failures, queue or run age, latency, error rates, unusual traffic and model budget exhaustion.

Keep backend CI and add frontend type/lint, unit and Playwright gates. Add integration contract, isolation and checkpoint recovery checks in CI against PostgreSQL. Deploy additive schema changes first with a one-time migration role, then backend, then frontend. Require a staging smoke test and explicit public release approval. For rollback, revert application deploys to compatible versions and disable model traffic through configuration. Keep graph version compatibility for paused runs or explicitly expire them. Handle destructive data recovery through a separately tested backup procedure. [Render deploys](https://render.com/docs/deploys) · [Render rollbacks](https://render.com/docs/rollbacks) · [Vercel rollback](https://vercel.com/docs/instant-rollback)
