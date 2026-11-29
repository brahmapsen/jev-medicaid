# FDE-0 summary

CoverageSignal AI has a PostgreSQL-backed FastAPI service, two synchronous LangGraph workflows and a separate Next.js portal using local mock data. The frontend worktree was clean on `main` at `0620e20` against its locally stored tracking ref. No backend Git repository was resolvable in the supplied checkout. Both assessments are source-level. [Repository audit](repository_audit.md)

Reuse the rules engine, case and task domain logic, evidence processing, Jev integrations and existing UI primitives. Keep the benchmark assets in place. The major gaps are visitor ownership, durable recovery and approvals, a narrow real frontend client, and verified quality for the proposed renewal workflow. [Capability assessment](existing_capabilities.md) · [Operating map](workflow_operating_map.md)

Build one bounded Medicaid Renewal Rescue graph using a fictional notice, evidence-linked extraction, deterministic policy applicability, a versioned Jev priority recommendation, an approval pause and simulated receipt/reassessment. Use additive PostgreSQL migrations for visitor isolation, checkpoints and auditable replay. Use the single-screen Next interface on Vercel and an isolated Render API backed by Supabase. [Architecture](target_architecture.md) · [PostgreSQL](postgresql_strategy.md) · [Frontend](frontend_redesign.md) · [Deployment](deployment_strategy.md)

Before FDE-1, identify the canonical backend checkout, verify its branch and capture both baseline SHAs. Use short-lived branches such as `fde/01-renewal-contracts` off each verified default branch in repos touched by a stage. Cross-link PRs, use compatible versioned contracts, and require CI and review before merging. Land additive backend contracts ahead of dependent UI changes. Record the release SHA pair and migration version. No branches were created or switched.

The learning sequence is discovery/contracts, deterministic tools and looping, structured model use, state and recovery, human-facing UI, evaluation/sandbox and a controlled demo. Approval is needed before starting FDE-1. [Roadmap](fde_learning_roadmap.md) · [Risks](risks_and_assumptions.md)
