# FDE-0A · Policy intelligence audit and agent design

The application has a fictional-policy extraction and approval pipeline, and the benchmark has a separate Maryland policy research catalog. Build the proposed Policy Analysis Agent as a staff-only authoring workflow that publishes reviewed rules. Renewal Rescue should consume a pinned release through deterministic lookup. Each workflow can run independently, and both exclude eligibility determinations.

This source audit builds on [FDE-0](../stage0/summary.md), including its [architecture](../stage0/target_architecture.md), [database strategy](../stage0/postgresql_strategy.md) and [roadmap](../stage0/fde_learning_roadmap.md). It involved no external document retrieval, provider calls, database connections or application changes.

## Current capability audit

Statuses apply to the inspected code paths. Live provider behavior and deployments were outside this audit.

| Capability | Status | Source evidence |
|---|---|---|
| Maryland policy research | Implemented as a research artifact | The manually maintained Stage 1A narrative and JSON cite COMAR, Maryland Department of Health (MDH), Maryland Health Connection (MHC), federal regulations and CMS guidance. The JSON contains rule families, source references, applicability, effective-date qualifiers and open questions. Stage 1D adds effective-dated benchmark checks; Stage 1E freezes its catalog and open questions. These research artifacts do not populate the runtime tables. [Research narrative](../../../../policy/maryland_magi_adults.md) · [Catalog](../../../../policy/maryland_magi_rules.json) · [Freeze](../../../../benchmark/stage1e/v1.0.0/frozen) |
| Runtime rule authorship | Mock or demonstration only | `demo_rules` hand-defines fictional rules in Python and `seed_database` persists them as approved fixtures. Uploaded material is also required to be fictional; live OpenAI can propose candidates, deterministic mock recognizes sample passages, and reviewers may author revisions. [Seeds, lines 56–101](../../../../app/db/seed.py#L56) · [Extraction, lines 88–131](../../../../app/services/policy_extractor.py#L88) · [Revision, lines 77–90](../../../../app/services/policy_review.py#L77) |
| External acquisition | Not implemented | The policy router accepts multipart bytes. It has no URL fetch or external policy retrieval step. OpenAI calls process supplied text. [Upload, lines 15–27](../../../../app/api/policies.py#L15) |
| Upload, list and detail | Implemented within demo | `upload_policy` requires an admin key, explicit fictional flag and nonblank title. `list_policies` and `get_policy` return stored pages, metadata and linked candidates. The read routes have no router-level admin dependency. `policy_response` associates candidates through the JSON source document ID. [Policy router, lines 12–37](../../../../app/api/policies.py#L12) · [Read helpers, lines 13–34](../../../../app/services/policy_review.py#L13) |
| Document processing | Implemented for bounded PDF text and UTF-8 text | `extract_document_text` verifies type, size and PDF signature, parses born-digital PDF pages with PyMuPDF, and checks extraction limits. Encrypted PDFs and files with no extractable text are rejected. `split_sections` creates page-bound chunks of about 6,000 characters with 200-character overlap. HTML and OCR are missing. [Parser and splitter, lines 25–80](../../../../app/services/policy_extractor.py#L25) |
| RAG, semantic search and agentic retrieval | Not implemented | Sections feed extraction sequentially in live mode. There is no section index, embedding store, search step or autonomous acquisition. Case-time lookup uses approved database rows and condition evaluation. [Section processing, lines 103–129](../../../../app/services/policy_extractor.py#L103) · [Approved rule loader, lines 90–102](../../../../app/services/case_assessment.py#L90) |
| Policy LangGraph and model use | Implemented within demo | `build_policy_graph` runs a fixed sequence of extraction, proposal, deduplication/validation and persistence. It compiles without a checkpointer; an external review endpoint handles approval after the graph ends. The inline OpenAI prompt treats supplied text as data, asks for exact quotes and uses strict `CandidateBatch` JSON schema. `condition_json` is subsequently parsed and validated separately. Disabled mode and provider failure can yield zero candidates with status/reason. [Graph, lines 28–72](../../../../app/workflows/policy_graph.py#L28) · [Prompt, lines 88–131](../../../../app/services/policy_extractor.py#L88) · [Proposal schema, lines 12–28](../../../../app/schemas/policies.py#L12) |
| Jev in policy processing | Not implemented | The policy graph calls `PolicyExtractor` and has no Jev step. The runtime case graph invokes Jev for evidence type, sufficiency and follow-up after deterministic assessment. The benchmark separately uses Jev for P1/P2/P3. [Policy graph](../../../../app/workflows/policy_graph.py#L28) · [Case graph](../../../../app/workflows/case_graph.py#L28) · [Priority classifier](../../../../app/services/priority_classifier.py) |
| Evidence validation and approval | Partially implemented | `validate_candidate` checks exact quote and page, supported condition grammar, date string presence, numeric/string operands and a bounded deadline pattern. A date elsewhere in a document and a matching quote alone do not establish that the rule interpretation follows. `review_rule` locks by rule ID, revalidates evidence, rejects unresolved/stale approvals and records reviewer, note and event. Reviewer name is supplied with the admin request. [Validator, lines 134–198](../../../../app/services/policy_extractor.py#L134) · [Review transaction, lines 37–74](../../../../app/services/policy_review.py#L37) |
| Persistence and provenance | Partially implemented | `PolicyDocument` stores bytes, extracted pages and JSONB metadata. `RuleVersion` stores version, status, effective date and JSONB data. Graph persistence includes source ID, page, section, quote and trace. Source URL, revision hash, field-level evidence and authority are absent from the runtime schema. `policy_review` queries ORM models directly. [Models, lines 49–69](../../../../app/db/models.py#L49) · [Persistence, lines 48–59](../../../../app/workflows/policy_graph.py#L48) |
| Applicability and version conflicts | Partially implemented | `evaluate_rules` filters approved rules by exact program/jurisdiction and effective start, then returns matched, not matched or insufficient data. There is no effective end, first-class exception model or cross-rule conflict detection. For a rule ID, approval immediately supersedes its previous version and rejects future starts relative to the earliest seeded case. Old assessments preserve their prior results. Fresh historical evaluation against the old release is unsupported. [Evaluation, lines 9–55](../../../../app/services/rules_engine.py#L9) · [Approval, lines 56–72](../../../../app/services/policy_review.py#L56) |
| Case-level consumption | Implemented with separate runtime and benchmark paths | Runtime `calculate` uses applicable demo rules for findings, flags and recommendations. Operational High/Medium/Low priority is computed separately from case facts and the runtime priority policy. The Stage 1E frozen Arm A supplies narrative/date, while Arm B adds deterministic findings for both classifiers. Stage 3B `policy_context` derives conservative findings from narrative and benchmark catalog. These paths neither search original documents nor read runtime policy tables for benchmark findings. [Runtime assessment, lines 77–110](../../../../app/services/case_assessment.py#L77) · [Stage 1D applicability, lines 35–90](../../../../benchmark/stage1d/policy.py#L35) · [Stage 1E freeze](../../../../benchmark/stage1e/v1.0.0/frozen) · [Stage 3B policy context, lines 110–139](../../../../benchmark/stage3b_pipeline.py#L110) |
| Policy tests | Implemented for current paths | Tests cover page extraction, size and scanned-PDF limits, strict output, wrong-chunk citations, unsupported operands, deadline windows, provider failure, approval and version conflicts. The integration tests exercise policy ingestion through case application and preserve historical results. This audit inspected tests without executing them. [Extraction tests](../../../../tests/test_policy_extractor.py) · [Integration tests](../../../../tests/test_stage3.py) |

## Actual data flow

```mermaid
flowchart TD
    U[Admin multipart fictional PDF or text] --> P[Text extraction by page]
    P --> O[Sections to OpenAI in live mode]
    P --> M[Fixture matching or disabled mode]
    O --> V[Deduplicate and validate candidates]
    M --> V
    V --> D[(PostgreSQL documents and candidate versions)]
    D --> L[Policy list and detail]
    D --> H[Separate admin review endpoint]
    H --> A[(Approved runtime rule versions)]
    S[Fictional authored seed] --> A
    A --> E[Deterministic date and condition checks]
    E --> C[Case findings and recommendations]
    J[Jev evidence classification] --> C
    R[Maryland research catalog and citations] --> B[Benchmark data and applicability checks]
    B --> F[Policy findings in policy-informed benchmark inputs]
    X[Missing in runtime: official URL fetch, OCR, search index, conflict resolution, checkpointed review]
```

## Scope and acquisition for the first document

Select one public official MDH/MHC renewal instruction, official Maryland manual or notice, or CMS document relevant to a Maryland renewal procedure. Choose a stable URL approved by a reviewer, born-digital PDF or readable static HTML, one explicit instruction on income verification or responding to an information request, a clearly named affected group, an identifiable page or section, and reviewable applicability timing. Prefer one source sufficient to establish the requirement. The reviewer should verify whether the document is governing authority, program guidance, or consumer explanation. This audit selects a document profile without selecting or retrieving a URL.

Use a small approved source registry recording exact URL, allowed origin and expected document type. Fetch within strict time, size and request limits. Recheck redirects against the allowlist and block credentials in URLs, private/link-local destinations and redirects to unapproved hosts. Validate format, retain original bytes and compute a content hash. Store requested and final URLs, title, issuer, authority classification, retrieval time, stated publication/revision dates and separate evidence for effective dates. An access time, cache header or publication date cannot establish effective applicability.

For HTML, extract visible main content with heading/section anchors, and retain a snapshot plus normalized text. Reuse existing PDF extraction with page references. Detect image-only or mixed pages with missing evidence and pause for manual review in the first slice. Any later OCR should retain the page image and OCR provenance and require human verification of material fields. A changed hash creates a new source revision and triggers review of linked rules. Keep prior snapshots for historical assessments. A supersession claim requires reviewed evidence and dates.

If federal and state materials appear inconsistent, record both authorities, scope, population, dates and competing passages. Block publication for the affected rule pending specialist review. A more recent document or a higher-level source label alone cannot resolve applicability. Classify retrieval issues by unavailable, rejected, transient or changed. Retry only transient failures and expose a reviewable terminal reason for the rest. Parse in a constrained environment, sanitize rendered snippets and treat every embedded instruction as untrusted. Model inputs cannot redirect fetches, invoke tools, select authorities or publish rules.

## Proposed bounded workflow

```mermaid
flowchart TD
    A[Validate approved source and start run] --> B[Fetch and snapshot]
    B --> C[Extract text and locate passages]
    C --> D[Propose one structured requirement]
    D --> E[Validate evidence and screen for conflicts]
    E -->|Evidence gap and budget remains| C
    E -->|Complete or unresolved| F[Persist draft or issue record]
    F --> G[Interrupt for authorized review]
    G -->|Corrected revision| E
    G -->|Approve exact valid revision| H[Publish in transaction]
    G -->|Reject or defer| I[Stop and retain audit]
    B -->|Failure after bounded retry| I
```

| Tool | Contract and decision authority |
|---|---|
| `fetch_policy_document` and `extract_document_text` | Approved registry entry → hashed snapshot and source metadata → page/section text. Deterministic. Reuse PDF extraction. Add constrained HTML extraction separately. |
| `retrieve_relevant_passages` | Snapshot ID and controlled renewal topic → a small ranked set of passages with headings, offsets and neighboring definitions. Begin with deterministic keyword/heading selection. A second pass may broaden to adjacent passages in the same snapshot or one preapproved corroborating source if required. No arbitrary URLs. |
| `extract_policy_requirements` | Passages and constrained schema → one proposal or explicit unknown fields. Reuse the structured model plumbing for language interpretation. Adapt the fictional prompt and proposal schema in a separate authoring path in a later stage. Compare with a manual structured authoring baseline. |
| `validate_source_evidence` and `detect_policy_conflicts` | Proposal, snapshots and relevant approved versions → exact-span, grammar, temporal and conflict checks. Reuse validation patterns. Deterministic checks flag overlap, contradictory values, undefined anchors and missing evidence. Human reviewers resolve semantic or legal conflicts. |
| `save_draft_policy_rule` and `request_human_review` | Validated proposal or diagnostic, snapshot hash and revision → immutable review artifact and checkpointed interrupt. Reuse review/version/audit patterns. Review screen must show excerpts, unknowns and conflict reasons. |
| `publish_approved_rule` | Staff-authenticated decision bound to unchanged draft, evidence hash and expected catalog revision → one approved version and catalog release. Deterministic transaction. Reject stale approvals, unresolved material issues and unauthorized actors. |

Typed state should record run/graph version, approved source ID, snapshot references and hashes, topic, evidence span references, candidate ID/version, validation and conflict results, attempt budgets, review state and publication ID. Keep original documents outside graph checkpoints. Provide only bounded passages and verified metadata to the extractor. Record provenance, chosen tool, input/output references, outcomes and reviewer decisions in an append-only trace.

Use PostgreSQL checkpoints with staff-owned thread IDs. Allow one retry for transient fetch/provider failures and one evidence expansion per run. Human correction creates a new revision and must pass validation. Bound corrections per run or require a fresh reviewed run. A denied approval, exhausted budget, missing evidence or unresolved conflict ends in a reviewable state. A staff reviewer can defer while evidence is outstanding. Provider calls run outside write transactions. Persist step results and use idempotency keys for snapshot, proposal and publication. Lock promotion and write the approval event, approved version and release pointer atomically. After restart, reconcile checkpoint state with the committed publication before replaying side effects.

This is primarily a deterministic pipeline with a bounded evidence-revision loop, one structured reasoning step and a human approval interrupt. LangGraph adds value for pausing and resuming review. A single-pass parse/draft path could also be conventional code. Multiple autonomous agents, vectors and scheduled crawling add no necessary capability to the first document.

## Structured policy representation

The existing authoring and executable contracts differ. `CandidateRule` accepts unknown date and condition in drafts. `Rule` requires a start date and supported condition grammar for evaluation. The research catalog includes source and applicability metadata separately. [Candidate schema](../../../../app/schemas/policies.py#L31) · [Executable schema](../../../../app/schemas/rules.py#L61) · [Research catalog](../../../../policy/maryland_magi_rules.json)

| Field | Runtime representation | Minimum change for official rules |
|---|---|---|
| Rule identifier, jurisdiction, program | Explicit, with fictional scope defaults | Preserve IDs/versioning. Require explicit Maryland scope and program for official rules. |
| Requirement type and population | No typed type/population; scope and limited condition grammar | Add a small renewal requirement type and explicit population with reviewed predicates. Unsupported predicates remain manual review. |
| Applicability conditions | Typed Boolean and comparison tree over fixed demo facts | Reuse narrowly where semantics match. Keep unknown outcomes explicit and extend the fact allowlist only for the selected requirement. |
| Required action and documentation | Recommendation text; no structured evidence list | Separate sourced required action from operational suggestion. Add optional named documentation, with evidence. |
| Deadline | `days_until` relative to a case renewal due date | Separate an actual notice date from a policy timing rule. Represent anchor, offset/unit and calculation convention only when verified. |
| Exceptions and consequences | No first-class fields | Store source-backed exceptions and consequences as nullable reviewed annotations. Do not evaluate unimplemented exceptions or infer adverse outcomes. |
| Effective start/end | Start only; drafts allow unknown | Add optional end with explicit inclusive/exclusive convention and distinguish verified open-ended from unknown. Keep publication and observed dates separate. |
| Source document, URL, passage and locator | Document ID, quote, page and section; no URL | Keep these references and add immutable revision hash, URL and authority on source record. Bind important fields to quoted spans. |
| Extraction confidence and unanswered questions | Model/status and `needs_review_reasons`; no calibrated confidence | Record structured questions and extraction provenance. Use evidence validation states instead of adding an uncalibrated numeric confidence gate. |
| Review status, version and approval history | Versioned statuses, reviewer/time and audit event notes | Reuse structure, derive reviewer from authenticated staff identity, and bind approval to candidate and source digests. Publish with release ID and explicit replacement metadata. |

Tag material fields as **explicit source statement**, **reviewer-confirmed normalization**, **interpretation**, or **unknown**. Keep model interpretations visible and outside executable fields until the source and reviewer establish the intended predicate. Preserve null for missing material data, including effective dates and exceptions. An unknown exception scope can make a rule unavailable for automated application even when its excerpt is correct.

## Handoff and acceptance gates

Renewal Rescue should read a pinned approved catalog release, select by program, jurisdiction, population and effective interval, evaluate known facts, and return findings with rule/version, source quote and unknown reasons. Exclude drafts and unresolved conflicts. Keep official rules distinct from demo seeds and frozen benchmark policy artifacts. Policy findings inform caseworker tasks and operational triage. Eligibility and unresolved Maryland work-reporting consequences remain outside automated decisions.

Before enabling the first document, verify exact citation spans, conditional scope, effective boundaries, rejection of ambiguous evidence, conflict handling, unauthorized publication denial, interruption/restart, duplicate resume handling and exclusion of drafts at case time. Use local fixtures for failure tests, then have an independent policy reviewer assess the selected official document before its first release. Implement neither workflow as part of FDE-0A.
