# Existing capabilities and reuse decisions

“Implemented” means runtime code exists. “Partial” indicates an observed gap for the proposed workflow. Deployment and observed user adoption are unverified.

| Capability | Status | Reuse decision and evidence |
|---|---|---|
| Case projections, task persistence and case events | Implemented | Reuse domain schemas and task/event operations where ownership and transaction boundaries can be supplied. [Mutations](../../../../app/services/case_mutations.py) · [Models](../../../../app/db/models.py) |
| Effective-dated policy evaluation | Implemented for configured approved rules | Wrap the deterministic evaluator directly. Extend its retrieval result with source passages, release IDs and unresolved findings for the demo. [Rules engine](../../../../app/services/rules_engine.py) |
| Policy document intake and review | Implemented | Retain admin-only extraction and approval services. Select a pre-reviewed policy subset for public workflow use. [Policy graph](../../../../app/workflows/policy_graph.py) |
| Runtime document classification | Implemented with disabled/mock/live modes | Wrap Jev evidence classification for approved fixtures when valuable. Its labels support evidence handling. [Jev classifier](../../../../app/services/jev_classifier.py) |
| Jev P1/P2/P3 classification | Implemented in benchmark path | Reuse the existing classifier through a versioned adapter with an explicit input recipe. Treat its output as queue advice and preserve frozen artifacts. [Priority classifier](../../../../app/services/priority_classifier.py) · [Stage 3B](../../../../benchmark/stage3b_pipeline.py) |
| Routine case assessment and explanations | Implemented with partial workflow fit | Reuse validated domain operations. Replace the public workflow orchestration boundary to gain durable approval and short transactions. [Assessment](../../../../app/services/case_assessment.py) · [Explanations](../../../../app/services/explanations.py) |
| Notice fact extraction | Partial | Reuse document parsing where suitable. Add an evidence-linked renewal notice fact contract, dates and ambiguity handling. Keep experimental benchmark extractors as regression references. [Document routes](../../../../app/api/documents.py) · [Stage 3E](../../../../benchmark/stage3e) |
| Frontend portals | Mock | Reuse accessible primitives, step and timeline patterns, and branding. Replace the mock data adapter for the new workflow. See `cvrgweb/src/components` and `src/lib/api/index.ts`. |
| Visitor ownership, durable pause/resume, cost budgets | Missing for the proposed public workflow | Add session-scoped contracts, persisted workflow checkpoints and metering before public access. The shared admin key covers a different boundary. [Security](../../../../app/core/security.py) · [Case graph](../../../../app/workflows/case_graph.py) |
| Datasets, prompts, benchmark runs and reports | Implemented research infrastructure | Preserve in place, including original dataset, Stage 1E, 3B, 3C, 3D and subsequent diagnostics. Release only explicitly reviewed runtime assets as separately versioned dependencies. [Datasets](../../../../datasets) · [Benchmarks](../../../../benchmark) |

Tool adapters should call existing service functions in-process. Where a service assumes a shared demo session or HTTP request, adapt ownership at the service boundary before reuse. The new endpoint contract should expose only fields needed by the renewal workflow.
