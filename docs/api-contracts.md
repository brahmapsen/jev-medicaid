# API contracts (Stage 1 design, Stage 3 implementation status)

Stage 2 and Stage 3 routes are now implemented, including policy review/version endpoints; Stage 4 mutations remain proposed. See README for the current mounted endpoint inventory. Base: /api/v1 except /health. JSON uses camelCase; Python attributes use snake_case with Pydantic aliases. Preserve exact frontend enum labels. Dates YYYY-MM-DD; timestamps UTC ISO 8601 with Z/offset. Return case objects and arrays directly (CoverageService compatibility); no universal data envelope. Missing single resources return 404, translated to null by a future adapter. Mutations return updated resource with 200, creation 201. Validation 422 uses FastAPI detail entries (loc/msg/type); 400 invalid operation, 401 missing/invalid admin key, 403 disabled operation, 409 invalid transition/version conflict, 413 size, 415 media type. Business errors use {detail: {code, message}}.

## Frontend mapping and endpoint inventory

| Service/page | Method/path | Request / response | Stage |
|---|---|---|---|
| Liveness | GET /health | {status: ok, service, stage: 3, demoOnly: true} | 1 |
| Demo metadata | GET /demo/status | demoOnly, referenceDate, seedVersion, caseCount, provider availability | 2 |
| resetDemoData | POST /demo/reset | admin; {referenceDate?} -> reset metadata | 2 |
| getCases / directory | GET /cases | filters -> RenewalCase[] | 2 |
| getCaseById / case detail | GET /cases/{case_id} | RenewalCase | 2 |
| getDocumentRequirements | GET /cases/{case_id}/documents | DocumentRequirement[] | 2 |
| getActivityHistory(caseId) | GET /cases/{case_id}/activity | ActivityEvent[] newest first | 2 |
| Assessment | POST /cases/{case_id}/assess | no caller facts -> persisted Assessment | 2 deterministic; 3 graph |
| History | GET /cases/{case_id}/assessments | Assessment[] newest first | 2 |
| getDashboardSummary | GET /dashboard/summary | DashboardSummary with additive metrics | 2 |
| Worklist | GET /worklist | shared filters -> RenewalCase[] | 2 |
| Task page | GET /follow-ups | caseId?, status?, dueOnOrBefore? -> FollowUpWithCase[] | 2 |
| createFollowUp | POST /follow-ups | {caseId,title,dueDate} -> FollowUpWithCase | 4 |
| completeFollowUp | PATCH /follow-ups/{task_id} | {status: Completed,note} -> task; reject already complete | 4 |
| submitDocument | POST /cases/{case_id}/documents | multipart requirementId + file -> submitted document and requirement | 4 |
| Classification | POST /documents/{document_id}/classify | {task: document_type or evidence_sufficiency} -> ClassificationResult | 3 |
| Policy ingestion | POST /policies/upload | multipart file + title + fictional=true -> policy with draft candidates | 3 |
| Policies | GET /policies | PolicyDocument[] | 3/4 |
| Rules | GET /rules | status?, jurisdiction?, program? -> RuleVersion[] | 3/4 |
| Rule history | GET /rules/{rule_id} | {ruleId,versions: RuleVersion[]} | 3/4 |
| Approve | POST /rules/{rule_id}/approve | admin; {version,reviewNote} -> immutable approved version | 3/4 |
| Reject | POST /rules/{rule_id}/reject | admin; {version,reviewNote} -> rejected version | 3/4 |
| Evaluate | POST /rules/evaluate | {caseId,referenceDate?} -> deterministic evaluation, approved rules only | 2 |
| Beneficiary dashboard | GET /beneficiary/{case_id}/renewal | RenewalCase | 4 |
| getMessages | GET /beneficiary/{case_id}/messages | Message[] chronological | 4 |
| sendMessage | POST /beneficiary/{case_id}/messages | {text,actor} -> Message; actor is demo-only input | 4 |

All paths below /api/v1. Static /rules/evaluate must be registered ahead of /rules/{rule_id} where relevant. Stage 3 delivers enough approval plumbing to demonstrate the policy pipeline; Stage 4 completes/version-hardens it.

## Additional routes required by the inspected frontend

| CoverageService method | Proposed endpoint | Contract |
|---|---|---|
| requestDocument | POST /cases/{case_id}/document-requests | {requirementId,message}; update requirement, request, message and activity atomically |
| reviewDocument | PATCH /cases/{case_id}/documents/{requirement_id}/review | {status,note}; human only; preserve frontend transition guards |
| addCaseNote | POST /cases/{case_id}/notes | {note} -> ActivityEvent |
| markCaseReviewed | POST /cases/{case_id}/reviews | no body -> ActivityEvent |
| updateCaseStatus | PATCH /cases/{case_id}/status | {status,note} -> RenewalCase; guarded transition |
| getActivityHistory() | GET /activity | caseId?, actor? -> ActivityEvent[] |
| getBeneficiaryById | GET /beneficiaries/{beneficiary_id}/case | RenewalCase |
| getDemoState | GET /demo/state | {version:1,referenceDate,cases}; adapter supplies selectedBeneficiaryId locally |
| selectBeneficiary | no server mutation | local selection among first five fictional beneficiaries |
| Rule versioning | POST /rules/{rule_id}/versions | admin; {baseVersion,rule,reviewNote} -> new draft, no in-place overwrite |

Additional routes are planned for Stage 4. HTTP adapter maps mutation resource responses to existing Promise<void> methods, then refreshes affected state. Backend alone cannot replace localStorage subscriptions.

## DTO definitions

RenewalCase mirrors every field in frontend domain.ts: caseId, beneficiaryId, beneficiaryName, renewalDueDate, renewalStatus, assignedCaseworker, preferredContactMethod, documentationRequirements, documentRequests, followUps, messages, activityHistory, workflowStage (0..6), priority (High/Medium/Low), priorityReasons. Add nullable householdSize, program, jurisdiction, incomeCurrent, incomePrevious, householdChanged, conflictingInformation, plus riskFlags and latestAssessmentId. No real identifiers. DocumentRequirement, DocumentRequest, FollowUp, Message, ActivityEvent and DocumentMetadata preserve existing fields exactly. Global task listings add caseId and beneficiaryName; nested tasks retain FollowUp shape.

RenewalStatus: Identified / In progress / Awaiting beneficiary / Documents received / In review / Submitted to agency / Outcome recorded. DocumentStatus: Required / Requested / Submitted / Under Review / Accepted / Needs Correction. FollowUp status: Pending / Completed. Actor: Care worker / Beneficiary / System; messages exclude System. Client timestamps on uploads are not authoritative; server supplies submittedAt.

List filters: search (name/beneficiary ID), priority (risk level alias), status (renewal status), missingOnly, assignedCaseworker, followUpStatus; sort=due-asc|due-desc|priority. Empty priority/status values mean no filter. Priority sorting High/Medium/Low then deadline then caseId for stable ties. Date filters dueFrom/dueTo are inclusive. Arrays are unpaginated for 32-case MVP; add pagination in a future contract version if needed.

Assessment: id, caseId, referenceDate, evaluatedAt, inputFacts, ruleResults, missingEvidence, conflictingEvidence, riskFlags, priority, priorityReasons, recommendedActions, classifications, workflowTrace, explanation and explanationSource. RuleResult: ruleId, version, status (matched/not_matched/insufficient_data), relevantFacts, missingFacts, resultingFlag, recommendedAction, explanation and source reference.

RuleVersion: ruleId, name, description, jurisdiction, program, effectiveDate, version, sourceDocumentId, sourcePage, sourceSection, sourcePassage, condition, resultingFlag, recommendedAction, status (draft/needs_review/approved/rejected/superseded), reviewer and reviewedAt. Conditions are typed JSON, for example {all:[{fact:"renewalDueDate",operator:"days_until",comparison:"gte",value:0},{fact:"renewalDueDate",operator:"days_until",comparison:"lte",value:7}]}. No arbitrary code, unsupported fact names or operators. Expired deadlines are separate rules.

ClassificationResult: task, status (evaluated/not_evaluated/deterministic_mock), label (nullable task-specific enum), confidence (nullable 0..1), probabilities (nullable map), modelId (nullable), evaluatedAt, humanReviewRequired, reason. Labels match requested Jev categories exactly; provider failures have null label/confidence and explicit reason. No silent fallback.

Input limits mirror frontend: nonblank trimmed text <=2000, IDs <=100, filenames <=255, case evidence <=5 MiB and PDF/PNG/JPEG. Policy text/PDF also <=5 MiB initially. Credentials never appear in DTOs. Unknown facts remain null instead of false/zero. Stage 2 case/rule/assessment DTOs are implemented; remaining DTOs arrive alongside their stage's endpoints.

## Stage 3 additive contracts

- POST /api/v1/classifications: admin, ClassificationInput {fictional:true,task,text?,requestedEvidence?,caseId?}. Follow-up facts always come from the database, not caller overrides.
- POST /api/v1/documents/{document_id}/classify: admin, {fictional:true,task?,text?}. Existing submitted metadata is required. An optional fictional description persists as evidence, without accepting the document.
- Policy upload requires multipart file/title/fictional=true and admin key. PolicyResponse retains pages, validated candidates and details containing extraction mode/model/status and workflow intermediate snapshots. GET policy detail is also implemented.
- Review inputs are {version,reviewer,reviewNote}; version creation uses {baseVersion,reviewer,reviewNote,candidate: CandidateProposal}. Draft/needs_review candidates keep nullable conditions/dates and explicit needsReviewReasons. Only validated latest drafts can activate.
- Assessment adds operationalRecommendations, explanationGeneration, workflowVersion and intermediateResults. Its primary flags/priority/actions remain deterministic. explanationSource may be deterministic or openai_grounded_template; mock/provider failure provenance is explicit. Historical Stage 2 assessments remain readable with default values for new fields.
- Live-mode assessment calls require X-Admin-Key. Read-only case/worklist/dashboard and rules/evaluate never call providers.

Actual OpenAPI is the executable contract; descriptions of unimplemented Stage 4 routes above remain design proposals.

## Stage 4 final implementation

All originally requested endpoints and additional frontend actions are implemented. See README for the grouped inventory and docs/openapi.json for executable schemas. No frontend files were modified.

- Case file upload is multipart file + requirementId + fictional=true, returns the updated RenewalCase (201). PDF/PNG/JPEG files are validated/stored, with protected GET /documents/{id}/content. A metadata-only seed entry has no downloadable file (404).
- Document request body: {requirementId,message}. Human review: {status: Under Review|Accepted|Needs Correction,note}. Notes: {note}. Status: {status,note}. Facts: {fictional:true,note,incomeCurrent?,householdSize?,householdChanged?,conflictingInformation?,renewalDueDate?}. Unknown facts may be null; deadlines cannot. All writes require admin.
- Follow-up create: {caseId,title,dueDate}. Completion PATCH: {status:Completed,note}; already completed ->409.
- Portal send: {fictional:true,text,actor:Care worker|Beneficiary}; returns Message (201). Beneficiary replies mark prior outreach as answered, without treating arbitrary message text as verified case facts.
- GET /demo/state returns version/referenceDate/cases; selectedBeneficiaryId stays client-local. Unseeded state ->409. GET /activity supports caseId/actor. GET /audit is admin-protected and paginated with caseId/action/limit/offset.
- GET /ready checks database migration versions and 32-case seed; /health remains process liveness. Render assessments require admin even with providers disabled, and Render's Blueprint disables reset.
- Dashboard metrics scope active cases. Worklist/cases and follow-ups accept activeOnly=true to select that same scope. Lists are still unpaginated at 32 records; audit listing is bounded.
- Mutation errors commit no partial state/activity/audit. Audit records are append-only at database level and survive reset; response X-Request-ID correlates each request to its audit entries and content-free request log.
