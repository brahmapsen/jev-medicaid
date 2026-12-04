# Repository audit

Source snapshot reviewed on November 28, 2026. Capability status describes inspected implementations. This audit did not start servers, run suites, connect to a database, or call providers.

| Checkout | Git evidence | Entry points |
|---|---|---|
| `cipprojs/cvrg` | Git could not resolve a repository from this directory. Branch, HEAD, and worktree status are unverified. | `app.main:app`, `Dockerfile`, `render.yaml` |
| `cipprojs/cvrgweb` | `main` at `0620e20`, clean against the local `origin/main` tracking ref. Remote state was not queried. | Next.js App Router in `src/app`, `package.json` |

## Backend

- `app/api` contains routers, `app/schemas` Pydantic contracts, `app/services` business logic, `app/workflows` two LangGraph workflows, `app/db` SQLAlchemy models/session setup and seed, `app/core` configuration/security, and `app/data` runtime fixtures and policy inputs. Services and handlers generally take SQLAlchemy sessions directly. [Application factory](../../../../app/main.py) · [Session setup](../../../../app/db/session.py)
- Python ≥3.12, with 3.13 in the Docker image. The uv lock pins FastAPI 0.162.0, Uvicorn 0.54.0, Pydantic 2.14.2, SQLAlchemy 2.0.57, psycopg 3.3.7, LangGraph 1.2.19, Typesafe SDK 0.7.5, and langchain-openai 1.7.4. The project also uses PyMuPDF, Pillow and python-multipart. [Project dependencies](../../../../pyproject.toml) · [Lockfile](../../../../uv.lock)
- PostgreSQL via SQLAlchemy and psycopg, with versioned SQL migrations and explicit demo seeding. Models cover cases, tasks, events, policy documents, rule versions and assessments. JSONB carries case and assessment payloads. Policy documents can store bytes in PostgreSQL. No database was queried. [ORM](../../../../app/db/models.py) · [Migrations](../../../../db/migrations) · [Seed](../../../../app/db/seed.py)
- The case graph locks and loads a case, computes deterministic assessment, invokes evidence classification, prepares recommendations and explanation, then saves assessment and trace. The policy graph extracts text, proposes candidates, validates them against source evidence and persists drafts. Both are synchronous and compiled without durable checkpointing. [Case graph](../../../../app/workflows/case_graph.py) · [Policy graph](../../../../app/workflows/policy_graph.py)

## API inventory

Paths in this table use the `/api/v1` prefix except health and readiness.

| Surface | Implementation |
|---|---|
| `GET /cases`, `/worklist`, case detail, documents, activity, assessment history, beneficiary lookup, global activity | Database queries and case projections. [Cases router](../../../../app/api/cases.py) |
| `POST /cases/{case_id}/assess`, notes, reviews, document requests, facts/status/document review mutations | Case graph and mutation services. Assessment requires an admin key on Render or with a live provider. [Cases router](../../../../app/api/cases.py) |
| `GET /dashboard/summary`, `GET/POST /follow-ups`, `PATCH /follow-ups/{task_id}` | Database aggregates and task management. [Dashboard](../../../../app/api/dashboard.py) · [Follow-ups](../../../../app/api/followups.py) |
| `POST /classifications`, document classification, case upload, document content | Jev evidence classifier, upload validation and stored document retrieval. [Documents](../../../../app/api/documents.py) |
| Beneficiary renewal and message reads, message creation | Case projection and stored messages. [Beneficiary](../../../../app/api/beneficiary.py) |
| Policy upload/list/detail, rule evaluate/list/history, approve/reject/version | Policy graph and deterministic evaluation against approved matching rules. [Policies](../../../../app/api/policies.py) · [Rules](../../../../app/api/rules.py) |
| `GET /audit`, `GET /health`, `GET /ready`, demo status/state/reset | Admin audit feed, process health, schema and seed readiness, shared demo state and gated reset. [Audit](../../../../app/api/audit.py) · [System](../../../../app/api/system.py) |

Administrative routes check `X-Admin-Key`. The shared key, global reads and CORS origin allowlist provide no visitor-specific identity or ownership. Runtime mode and credentials are managed by environment settings. The Render blueprint requires database/admin credentials, disables reset and disables both model providers. Commit checks and a health probe are configured. Live deployment and environment values remain unverified. [Security](../../../../app/core/security.py) · [Settings](../../../../app/core/config.py) · [Render](../../render.yaml)

## Policies, providers and evaluation

- Runtime rule evaluation filters approved rules by jurisdiction, program and effective date relative to assessment. Candidate extraction and drafts are distinct from approved rules. Benchmark applicability, frozen policy sources and unresolved Maryland work-reporting questions remain separate inputs. [Rules engine](../../../../app/services/rules_engine.py) · [Policy review](../../../../app/services/policy_review.py) · [Policy artifacts](../../../../policy) · [Stage 1E freeze](../../../../benchmark/stage1e/v1.0.0/frozen)
- The runtime Jev service classifies document type, evidence sufficiency and follow-up. The runtime graph uses deterministic High/Medium/Low assessment priorities. Separately, the Jev and GPT baselines classify P1/P2/P3 and expose benchmark-specific confidence/review behavior. OpenAI also has runtime rule-extraction and grounded explanation services. [Evidence classifier](../../../../app/services/jev_classifier.py) · [Case assessment](../../../../app/services/case_assessment.py) · [Jev priority](../../../../app/services/priority_classifier.py) · [GPT baseline](../../../../app/services/llm_priority_classifier.py) · [Policy extractor](../../../../app/services/policy_extractor.py) · [Explanations](../../../../app/services/explanations.py)
- Case events, assessment traces and the audit API provide operational history. Central monitoring, cross-service correlation and durable workflow recovery are design gaps. Existing pytest coverage includes configuration, classification, rules, migrations and benchmark regressions. CI uses PostgreSQL 16 and a locked uv install, runs tests and checks the image build. Historical datasets and reports reside in several trees. [Tests](../../../../tests) · [Backend CI](../../../../.github/workflows/test.yml) · [Datasets](../../../../datasets) · [Benchmark](../../../../benchmark) · [Evaluation](../../../../evaluation)

## Frontend

Relative paths below refer to `cipprojs/cvrgweb`.

| Area | Source evidence |
|---|---|
| Stack | `package.json` pins Next.js 15.5.28 and React 19.1.1, with TypeScript ^5.9.2, Tailwind ^3.4.1, Zod ^4.1.0, Lucide, Recharts and Playwright. |
| Routes | `src/app/page.tsx` selects a role. `/care-worker` has dashboard, worklist, case detail, follow-ups, activity and beneficiaries. `/beneficiary` has dashboard, documents, messages and help. |
| Components | `src/components` includes shared primitives, branding, portal shell, case workflow/timeline and document upload. |
| Data and identity | `src/lib/api/index.ts` returns `MockCoverageService` over a browser `LocalDemoRepository`. `src/lib/mock` contains fixture and priority logic. `NEXT_PUBLIC_API_BASE_URL` is reserved. The role selector and local state provide a simulated workflow. |
| Validation | Unit and Playwright tests live in `tests`. No frontend GitHub Actions workflow was present in this checkout. |

The browser uses mock data independently of the FastAPI database and its seed. Launching FastAPI in deterministic mock mode controls the model adapters. Case read endpoints still use PostgreSQL demo records.
