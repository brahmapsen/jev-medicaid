# Target architecture

Use one typed LangGraph per renewal thread, one fictional case per visitor session and a fixed tool sequence. Keep policy, authorization and state transitions deterministic. Permit structured model extraction and an evidence-grounded outreach draft only where language interpretation adds value. Jev supplies operational prioritization advice. Human review controls acceptance of consequential actions.

```mermaid
flowchart TD
    A[Load approved sample notice] --> B[Extract and validate facts]
    B --> C[Retrieve effective-dated policy]
    C --> D[Compute deadlines and evidence gaps]
    D --> E[Call Jev and build draft plan]
    B -->|Unresolved critical facts| H[Pause for review]
    E --> H
    H -->|Revise validated inputs| C
    H -->|Approve matching revision| I[Save simulated plan once]
    H -->|Decline or escalate| T[Stop with recorded reason]
    I --> J[Pause for simulated receipt]
    J -->|Receive allowlisted fixture| C
    J -->|Close or expire| T
```

## State and boundaries

| State fields | Contract |
|---|---|
| Identity | Server-assigned session, thread, case and graph version. Resolve ownership server-side before loading, resuming or searching. |
| Intake | Fixture ID and version, explicit assessment date, validated facts, citations with source IDs and spans, unknown/ambiguous fields. |
| Policy context | Pinned policy release, matched rule/effective-date references, explicit unresolved findings. |
| Plan | Source revision, proposed operational priority, raw classifier label and threshold/review reason, document checklist and outreach draft. Store provider provenance and timing without credentials. |
| Control | Status, revision, approval record reference, previous receipt ID, attempt and reassessment counts, terminal reason. |

Use serializable Pydantic structures. Keep current drafts and typed references in checkpoints, durable tasks and approvals in business tables, and raw fixtures in a read-only release. Start each call with current facts, relevant policy passages and explicit questions. Cap passage size and avoid sending the accumulated chat or timeline. Keep approved values and source history available by reference.

## Tool contracts

| Tool | Input → validated output | Boundary |
|---|---|---|
| Read notice | Allowlisted fixture ID/version → text and source spans | Read-only. Model proposes fields with quotes; deterministic validation checks spans, date formats and provenance. |
| Find policy | Assessment date, geography, program, verified facts and release → matched rules, passages and unresolved reasons | Direct approved-rule evaluator. Filter future-effective rules and require verified facts. |
| Assess | Validated facts and policy findings → dated tasks, identified evidence gaps and review reasons | Deterministic date math and routing. Retain conflicts and require review when critical facts are missing. |
| Prioritize | Versioned Jev input derived from current case → enum label, confidence, provider metadata and optional abstention | Reuse the priority implementation through a pinned adapter. Preserve original input semantics or evaluate any changed representation separately. |
| Draft | Validated facts, evidence links and gaps → linked checklist, outreach draft and unanswered questions | Static templates first. Optional structured OpenAI draft with strict schema and evidence checks. |
| Apply decision or receipt | Owned thread ID, expected revision, action enum and idempotency key → new revision and event ID | Server checks approval binding and allowlisted receipt. Transaction persists tasks, receipt and event. |

Each invocation stops at a durable decision, simulated receipt wait, escalation or close. Start with one transient retry per provider call, a bounded request and provider timeout, up to three simulated receipts and an overall per-session cost and execution cap. Validation failures and budget exhaustion pause with a visible reason. Uncertain classifications enter review. Never derive employment exemptions or enforcement consequences from unresolved Maryland policy.

## Recovery and approval

Persist a checkpoint at boundaries using a PostgreSQL LangGraph saver. Use an interrupt for approval or new information. Require an expected revision, authenticated session and approved plan digest when resuming. Serialize resumes for a thread, reject stale revisions, and make retries with the same payload return the prior result. Use unique business effect keys and a persisted step/command ledger to reconcile a committed task when a checkpoint write fails. Keep provider calls outside write transactions. Resume after restart with recorded provider outputs where available, and send ambiguous provider completion to review when a safe retry cannot be established. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) · [Durable execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)

Expose a session-owned timeline of source versions, progress, tool outcomes, review decisions and effects. Treat extracted text as untrusted input. Fixed tool routing, fixture allowlists, bounded structured outputs and evidence checking limit its authority. No eligibility decision, external outreach or submission tool is in scope.
