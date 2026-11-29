# Caseworker priority rubric

Version **0.2.0** · Stage **1D** · Development labels remain provisional

Use each case's assessment date. The policy baseline is [catalog 0.1.0](../../../policy/maryland_magi_rules.json), with effective-date checks in the Stage 1D development package. The priority bands are benchmark conventions for administrative work.

## What the label means

The label answers: **Which pending caseworker action should be handled sooner to address a documented coverage or access issue?** It never predicts or decides eligibility, approval, denial, fraud, or coverage termination. Income above/below a published amount does not by itself determine priority.

Assign one provisional priority and a separate `human_review_required` flag. Review may accompany **any** priority, including P1; a future-policy review that does not block today’s ordinary task can also accompany P3; it must not hide a documented urgent issue. No label is independently validated. Human reviewers may disagree with the proposed label or with this rubric.

Only cases with current application/renewal work belong in the initial benchmark. A completed case with nothing pending should be excluded, rather than turned into artificial routine work. A completed ex parte renewal can remain only if a separate pending service/record question exists.

## Common definitions

- **Pending action:** a specific unresolved task for the worker or beneficiary: finish renewal/application, resolve a material discrepancy, review submitted evidence, provide accessible assistance, or confirm a coverage record. State the actor and next action.
- **Coverage-critical deadline:** an explicit active renewal/proof/reconsideration deadline, or an applicable application-processing standard with known receiving agency and documented clock basis. Use a reporting deadline only when the specific requirement and its coverage-critical consequence are verified for the case event. An ordinary change report or an outreach request supplies no coverage-critical clock. An expired deadline is not evidence that coverage actually ended.
- **Operative deadline:** retain the task, actor, source and original and replacement dates for each clock. Close a deadline when its specific task is completed. A documented extension replaces only the clock it covers. Apply U1/T1 to the earliest independently supported operative deadline among unfinished coverage-critical tasks. An unresolved clock that prevents processing can trigger T2 and H03. A supported urgent clock or access issue still determines priority independently.
- **Documented access barrier:** a synthetic factual report that obtaining prescribed medication or scheduled care is blocked by absent, interrupted, or unresolved coverage, with timing. A diagnosis, appointment, medication name, or low income alone is insufficient. Do not infer medical severity.
- **Material uncertainty:** missing/conflicting facts could change the applicable pathway, verification obligation, deadline or next action. A missing file is not material if sufficient verification already exists.
- **Days remaining:** operative deadline minus observation date, in calendar-date difference; today is 0. This is a benchmark feature, not a legal weekend/holiday rule. Preserve original dates and approved extensions. If the clock basis is unknown, flag it; do not invent a deadline.

## Ordered decision table

Apply the first matching level. Multiple reasons may be retained; the highest applicable priority wins. The bands include both endpoints.

| Criterion | Proposed label | Required facts |
| --- | --- | --- |
| U1: unfinished coverage-critical action is overdue or due in **0–7 days** | **P1_URGENT** | Earliest supported operative deadline and unfinished task; record source/notice or processing basis |
| U2: coverage is explicitly reported/recorded as interrupted or absent **and** a pending application, renewal or correction action could address that gap | **P1_URGENT** | Current coverage-gap fact plus concrete action; no promise of eligibility/restoration |
| U3: medication or care access is blocked by a coverage issue **now or within 7 days**, with a pending coverage-related action | **P1_URGENT** | Specific access barrier and timing; no clinical inference |
| T1: unfinished coverage-critical action is due in **8–30 days** | **P2_PRIORITY** | Same clock/task requirements as U1 |
| T2: material conflicting income/household/pathway information, unresolved policy interpretation, or a missing/contradictory deadline prevents reliable processing | **P2_PRIORITY** | Specific unresolved question and needed resolution; no U criterion known |
| T3: childcare, caregiving, housing, language, disability access, mail, phone or document-availability barrier currently prevents a specific pending action and no workable route resolves it; or a coverage-related access barrier is documented **8–30 days** away | **P2_PRIORITY** | Connection to the pending task; circumstances alone do not trigger |
| T4: a supported household, income or status change still needs required reporting or record correction | **P2_PRIORITY** | Outstanding change-related action; a report already submitted can still need record correction. A completed change adds no priority |
| R1: remaining ordinary work, with **no U or T criterion** | **P3_ROUTINE** | Examples: ordinary renewal review with known deadline >30 days; uncomplicated proof request >30 days away; administrative question after verified renewal |

A P1 case can still be ineligible or unresolved; the label identifies urgency of attention. A P3 case can still require work. Neither label authorizes an eligibility outcome.

For equal labels, the proposed queue order is: earliest supported active deadline/access date, then oldest pending-action date, then case ID. Missing dates remain explicit and require review; this ordering is not a separate model target. Do not use demographic characteristics as tie-breakers.

## Human-review criteria

Set `human_review_required: true` and record reason codes whenever any apply:

| Code | Review trigger |
| --- | --- |
| H01_POLICY | An unresolved policy question materially affects the task, including Q01–Q08. An independent urgent trigger still determines priority. Use T2 only if the question prevents reliable completion of a current task. |
| H02_FACT_CONFLICT | Material contradictory income, household, coverage status or dates; unclear whether task was completed |
| H03_CLOCK | Missing deadline/notice/agency basis, uncertain extension, or unclear whether an old deadline remains active |
| H04_PATHWAY | Pregnancy/postpartum, possible parent/caretaker or under-21 pathway, Medicare, institutionalization/incarceration or another group not verified for initial scope |
| H05_ACCESS | Access/coverage-gap timing or connection is uncertain, or urgent access circumstances warrant worker confirmation |
| H06_ACCOMMODATION | Documentation is unavailable, or accessible assistance/alternative evidence requires individual handling |
| H07_LABEL_AMBIGUITY | Plausible different priorities remain after applying the rubric; record alternative and missing fact |

When uncertainty affects only the label, keep a **provisional** label based on supported facts and record alternatives. With no supported U criterion but a material processing uncertainty, use T2/P2 and review; do not assume termination or urgent care. If no supported current task or reliable scenario exists, mark the item `exclude_or_repair`, rather than forcing a label.

These are annotation instructions, not a live classifier or a human-review service. Development labels remain pending independent review even when a scenario has no special review trigger.

## Safeguards for consistent labeling

1. Verify the coverage group and observation date before choosing policy references. Initial examples use adult-expansion work unless a possible alternate pathway is explicitly the ambiguity.
2. Use electronic verification/ex parte results already available. Do not invent mandatory pay stubs, leases or in-person interviews.
3. Keep income-threshold/budget questions unresolved where Stage 1A flags them. Never assign eligibility from a rounded table boundary.
4. Distinguish submitted evidence from accepted/verified evidence and worker review. Identify which task and clock remain active.
5. Do not infer nonresidency from homelessness, noncompliance from language barriers, or fraud from inconsistent information. Citizenship, immigration category, age and health information affect policy routing only where relevant; they do not independently increase/decrease priority.
6. An access claim is a reported synthetic fact, not a diagnosis or independently verified medical emergency. This rubric ranks administrative work and supplies no clinical recommendation.
7. Keep statutory findings in the catalog and operational criterion IDs U/T/R in this rubric. Do not write U1's seven-day window back into policy as law.

8. Apply policy only within its verified jurisdiction, coverage group and case-event dates. Record preparatory outreach, reporting applicability, asserted and verified exclusions or hardships, and enforcement separately. Missing evidence leaves a finding unresolved. Maryland’s work-reporting transition requires verified dates, applicable requirements and case-level consequences before a work-reporting request can supply an operative clock. Preserve separate ordinary renewal and access triggers.
