# Caseworker priority rubric

Version: **0.1.0** · Stage **1B** · Status: **authorized for Stage 1C synthetic generation; labels remain provisional**

Observation date: **2026-11-15**. Policy baseline: [Stage 1A findings](policy/maryland_magi_adults.md), [catalog 0.1.0](policy/maryland_magi_rules.json). Authorization to proceed to Stage 1B does not resolve the catalog's open questions or certify eligibility. This rubric proposes operational judgments for a synthetic benchmark; its time bands are **benchmark design choices, not Maryland mandates or clinical triage standards**.

## What the label means

The label answers: **Which pending caseworker action should be handled sooner to address a documented coverage or access issue?** It never predicts or decides eligibility, approval, denial, fraud, or coverage termination. Income above/below a published amount does not by itself determine priority.

Assign one provisional priority and a separate `human_review_required` flag. Review may accompany **any** priority, including P1; a future-policy review that does not block today’s ordinary task can also accompany P3; it must not hide a documented urgent issue. No label is independently validated. Human reviewers may disagree with the proposed label or with this rubric.

Only cases with current application/renewal work belong in the initial benchmark. A completed case with nothing pending should be excluded, rather than turned into artificial routine work. A completed ex parte renewal can remain only if a separate pending service/record question exists.

## Common definitions

- **Pending action:** a specific unresolved task for the worker or beneficiary: finish renewal/application, resolve a material discrepancy, review submitted evidence, provide accessible assistance, or confirm a coverage record. State the actor and next action.
- **Coverage-critical deadline:** an explicit active renewal/proof/reconsideration deadline, or an applicable application-processing standard with known receiving agency and documented clock basis. A reporting deadline alone does not meet this definition. An expired deadline is not evidence that coverage actually ended.
- **Active deadline:** the relevant task is unfinished and the deadline has not been replaced by a documented extension. Do not reuse an old proof deadline after adequate evidence is submitted; a remaining agency-review task has its own renewal/processing clock.
- **Documented access barrier:** a synthetic factual report that obtaining prescribed medication or scheduled care is blocked by absent, interrupted, or unresolved coverage, with timing. A diagnosis, appointment, medication name, or low income alone is insufficient. Do not infer medical severity.
- **Material uncertainty:** missing/conflicting facts could change the applicable pathway, verification obligation, deadline or next action. A missing file is not material if sufficient verification already exists.
- **Days remaining:** active stated deadline minus observation date, in calendar-date difference; today is 0. This is a benchmark feature, not a legal weekend/holiday rule. Preserve original dates and approved extensions. If the clock basis is unknown, flag it; do not invent a deadline.

## Ordered decision table

Apply the first matching level. Multiple reasons may be retained; the highest applicable priority wins. The bands include both endpoints.

| Criterion | Proposed label | Required facts |
| --- | --- | --- |
| U1: unfinished coverage-critical action is overdue or due in **0–7 days** | **P1_URGENT** | Active deadline and unfinished task; record source/notice or processing basis |
| U2: coverage is explicitly reported/recorded as interrupted or absent **and** a pending application, renewal or correction action could address that gap | **P1_URGENT** | Current coverage-gap fact plus concrete action; no promise of eligibility/restoration |
| U3: medication or care access is blocked by a coverage issue **now or within 7 days**, with a pending coverage-related action | **P1_URGENT** | Specific access barrier and timing; no clinical inference |
| T1: unfinished coverage-critical action is due in **8–30 days** | **P2_PRIORITY** | Same clock/task requirements as U1 |
| T2: material conflicting income/household/pathway information, unresolved policy interpretation, or a missing/contradictory deadline prevents reliable processing | **P2_PRIORITY** | Specific unresolved question and needed resolution; no U criterion known |
| T3: housing, language, disability access, mail, phone or document-availability barrier is currently preventing completion; or a coverage-related access barrier is documented **8–30 days** away | **P2_PRIORITY** | Connection to the pending task; circumstances alone do not trigger |
| T4: a household/income/status change still needs reporting or record correction | **P2_PRIORITY** | Outstanding change-related action; reported/completed changes do not trigger |
| R1: remaining ordinary work, with **no U or T criterion** | **P3_ROUTINE** | Examples: ordinary renewal review with known deadline >30 days; uncomplicated proof request >30 days away; administrative question after verified renewal |

A P1 case can still be ineligible or unresolved; the label identifies urgency of attention. A P3 case can still require work. Neither label authorizes an eligibility outcome.

For equal labels, the proposed queue order is: earliest supported active deadline/access date, then oldest pending-action date, then case ID. Missing dates remain explicit and require review; this ordering is not a separate model target. Do not use demographic characteristics as tie-breakers.

## Human-review criteria

Set `human_review_required: true` and record reason codes whenever any apply:

| Code | Review trigger |
| --- | --- |
| H01_POLICY | Catalog Q01–Q08 affects the case: rounding, budget period, household election, verification tolerance, effective dates, immigration exceptions, future applicability, clock conventions |
| H02_FACT_CONFLICT | Material contradictory income, household, coverage status or dates; unclear whether task was completed |
| H03_CLOCK | Missing deadline/notice/agency basis, uncertain extension, or unclear whether an old deadline remains active |
| H04_PATHWAY | Pregnancy/postpartum, possible parent/caretaker or under-21 pathway, Medicare, institutionalization/incarceration or another group not verified for initial scope |
| H05_ACCESS | Access/coverage-gap timing or connection is uncertain, or urgent access circumstances warrant worker confirmation |
| H06_ACCOMMODATION | Documentation is unavailable, or accessible assistance/alternative evidence requires individual handling |
| H07_LABEL_AMBIGUITY | Plausible different priorities remain after applying the rubric; record alternative and missing fact |

When uncertainty affects only the label, keep a **provisional** label based on supported facts and record alternatives. With no supported U criterion but a material processing uncertainty, use T2/P2 and review; do not assume termination or urgent care. If no supported current task or reliable scenario exists, mark the item `exclude_or_repair`, rather than forcing a label.

These are annotation instructions, not a live classifier or a human-review service. All 15 examples below remain pending independent review even where the scenario does not trigger one of these special review criteria.

## Safeguards for consistent labeling

1. Verify the coverage group and observation date before choosing policy references. Initial examples use adult-expansion work unless a possible alternate pathway is explicitly the ambiguity.
2. Use electronic verification/ex parte results already available. Do not invent mandatory pay stubs, leases or in-person interviews.
3. Keep income-threshold/budget questions unresolved where Stage 1A flags them. Never assign eligibility from a rounded table boundary.
4. Distinguish submitted evidence from accepted/verified evidence and worker review. Identify which task and clock remain active.
5. Do not infer nonresidency from homelessness, noncompliance from language barriers, or fraud from inconsistent information. Citizenship, immigration category, age and health information affect policy routing only where relevant; they do not independently increase/decrease priority.
6. An access claim is a reported synthetic fact, not a diagnosis or independently verified medical emergency. This rubric ranks administrative work and supplies no clinical recommendation.
7. Keep statutory findings in the catalog and operational criterion IDs U/T/R in this rubric. Do not write U1's seven-day window back into policy as law.

## Fifteen examples for approval

All examples are fictional vignettes observed on **2026-11-15**. Dates/deadlines are supplied scenario facts, not outputs of an eligibility engine. Monetary amounts are monthly unless specified. “Review” is the special ambiguity/escalation flag, not a claim that any example has received independent review. The [machine-readable examples](policy/priority_examples.json) preserve a separate narrative and annotation object.

| ID | Case facts and pending action | Proposed label; criterion | Special review | Rationale and policy references |
| --- | --- | --- | --- | --- |
| MD-EX-001 | Renewal due Nov 20; income verification unresolved; electronic match unavailable. Worker must arrange permissible proof and finish renewal. | P1_URGENT · U1 | No | Five days to an active renewal deadline. Missing proof is grounded in the failed verification attempt. MD-R02, MD-V01, MD-V03. |
| MD-EX-002 | Signed adult application pending; portal records no current coverage. Beneficiary reports pharmacy cannot bill coverage and prescribed medication supply ends Nov 18. | P1_URGENT · U2, U3 | H05_ACCESS | Current recorded gap and reported barrier within three days; expedite coverage-related handling without promising approval or making a clinical inference. MD-P01, MD-V01. |
| MD-EX-003 | Renewal due Nov 13 remains incomplete on Nov 15; required correction outstanding. Portal still says active; no termination notice supplied. | P1_URGENT · U1 | H02_FACT_CONFLICT, H03_CLOCK | Supported overdue renewal task; actual coverage status/action dates need confirmation. Do not convert the overdue deadline into a coverage-loss claim. MD-R02, MD-D01. |
| MD-EX-004 | Signed application received Oct 14 by Department/designee other than local health department. Agency record gives processing target Nov 13; no decision or extension recorded. | P1_URGENT · U1 | No | Recorded processing target passed two days ago. This is agency attention, not denial for delay. MD-P02, MD-P03. |
| MD-EX-005 | Procedural termination effective Nov 1 is recorded; renewal was returned Nov 10 and awaits reconsideration. Portal still records no coverage. | P1_URGENT · U2 | No | Existing gap plus pending reconsideration; timely return does not itself guarantee reinstatement. MD-R03. |
| MD-EX-006 | Renewal due Dec 5; electronic income unavailable; ordinary requested employer statement is pending. Stable contact and no access barrier reported. | P2_PRIORITY · T1 | No | Twenty days remain to finish a supported verification task. MD-R02, MD-V01, MD-V03. |
| MD-EX-007 | One-person renewal due Dec 20; wages reported as exactly $1,835.40. Worker is waiting for a precise threshold interpretation. | P2_PRIORITY · T2 | H01_POLICY | A rounding-boundary question blocks processing although deadline is 35 days away. No eligible/ineligible conclusion. MD-A02, MD-A03; Q01. |
| MD-EX-008 | Seasonal worker's application awaits income review; current monthly income is $900 but projected annual income is $25,000. Agency clock is not recorded. | P2_PRIORITY · T2 | H01_POLICY, H03_CLOCK | Budget-method question and missing clock require resolution; do not average or assume urgency. MD-I04, MD-P02; Q02. |
| MD-EX-009 | Renewal due Dec 20; beneficiary has no stable address or phone and did not receive the requested residency-proof notice. An outreach partner can relay contact; worker must arrange assistance/alternatives. | P2_PRIORITY · T3 | H06_ACCOMMODATION | Current completion barrier warrants attention despite 35-day deadline. Housing instability alone is not nonresidency. MD-N01, MD-V02, MD-V03. |
| MD-EX-010 | Beneficiary reports marriage Nov 12; spouse lives with them. Record still shows single-person household; reporting/correction is outstanding. Renewal is due Dec 20. | P2_PRIORITY · T4 | No | Correct the household and report the change; do not continue using old size/income. No coverage-critical seven-day trigger is asserted for reporting alone. MD-H01, MD-R04. |
| MD-EX-011 | Renewal due Dec 20; electronic verification unavailable and an ordinary employer letter is outstanding. Beneficiary can provide it, has reliable contact and no processing/access barrier reported. | P3_ROUTINE · R1 | No | Straightforward incomplete documentation, 35 days remaining; no supported U/T criterion. MD-R02, MD-V01, MD-V03. |
| MD-EX-012 | Ex parte renewal succeeded through Nov 2027; beneficiary asks whether another pay stub is needed. No discrepancy, correction request or access issue exists. Worker response is pending. | P3_ROUTINE · R1 | No | Answer an administrative question using completed verification; do not manufacture a document requirement. Future renewal frequency is not decided here. MD-R01, MD-V01. |
| MD-EX-013 | Renewal due Dec 20; beneficiary and electronic source both show $1,200 wages, household one, and compatible verification is recorded. Evidence review/normal completion remains pending. | P3_ROUTINE · R1 | No | Known ordinary review more than 30 days away; no additional proof burden. No eligibility claim from income alone. MD-V01, MD-R02. |
| MD-EX-014 | Renewal due Dec 20; wages $1,000, child support $300 and gifts $200 are separately recorded and reviewed for countability. No unresolved discrepancy or other issue; routine final review pending. | P3_ROUTINE · R1 | No | Ordinary verified component review; noncountable items do not create urgency. No child is applying in this vignette; adult pathway is already recorded. MD-I03, MD-R02. |
| MD-EX-015 | Renewal due Nov 20 was replaced by a documented Jan 5, 2027 response extension. Proof remains outstanding but is readily obtainable; no access or other barrier reported. Worker is maintaining the follow-up. | P3_ROUTINE · R1 | H01_POLICY | Fifty-one days to the supplied extended date, so old five-day clock does not trigger U1. The extension is a confirmed scenario fact. Future policy must be reviewed before any 2027 determination; it does not block today’s ordinary follow-up. No 2027 eligibility rule inferred. MD-R02; Q07, Q08. |

Examples deliberately include 5 per proposed priority; this is an explanatory balance, **not** a target distribution or measured performance. Examples 001/006/011 illustrate a 5/20/35-day ladder; 015 illustrates replacement of an old deadline. No independent human validation has occurred.

## Review and reproduction contract for the next stage

The user authorized Stage 1C with “complete the next step.” The seven-/thirty-day bands, current-gap rule, access-barrier rule, P2 uncertainty handling and extension handling remain operational design choices, not independently validated priorities. Unresolved policy facts remain unresolved even if the priority rubric is approved.

Stage 1C creates 200 reproducible synthetic records with fixed seed, separate fact/narrative/annotation exports, blind human-review and disagreement files, and validation reports; see [dataset instructions](datasets/maryland_magi_adults/README.md). Reviewers should label from narratives without seeing provisional labels/rationales, then compare and record disagreements without overwriting independent judgments. Narrative export will exclude labels, rubric criteria, policy IDs, generation strata and labeling rationales. The original 15 examples remain illustrative; the separate Stage 1C release contains the generated records.

## Local artifact checks

```bash
cd /home/bsen/hlth/cipprojs/cvrg
.venv/bin/python policy/validate_artifacts.py
.venv/bin/python policy/validate_priority_examples.py
```

Both checks passed: Stage 1A references/schema remain consistent; all 15 examples have valid policy references, rubric criteria, dates and separate annotations. Proposed distribution: **5 P1, 5 P2, 5 P3**; **6 special human-review flags**. These checks do not verify policy accuracy or independently validate priorities. No database, model calls or backend regression tests are needed for these documentation/JSON changes.

**Stage 1B approval gate passed by the user’s instruction to complete the next step. Stage 1C is limited to synthetic data and validation; Jev/LLM work, model evaluation and frontend integration remain outside this authorization.**
