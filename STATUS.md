# Final project status

**Completed and published.** The [README](README.md#publication) records Eventum Jev Builds [Entry 010](https://www.eventum.ai/jev-builds/medicaid-caseworker-triage). The last stage, **3G**, stopped before inference when the frozen deadline preprocessing failed its safety gate. Neither provider received a request.

For research scope see [Goals](GOALS.md). For the sequence of experiments see [Historical roadmap](PLANS.md). The tables below summarize the repository's recorded experiments. Follow each row to its report for the full results.

## Classification results

Each pair lists **Jev first, GPT-4o-mini second**. Agreement counts raw choices matching the provisional synthetic priority across the entire cohort, including cases sent to review. P1 recall counts raw P1 choices among urgent references. The last column uses the same provider order.

| Report and evidence type | Cases | Raw agreement | Raw P1 recall | Sent to review |
| --- | ---: | --- | --- | --- |
| [Original exploratory split](docs/priority-stage3-live-results.md) | 40 | 97.5% / 75.0% | 10/10 / 10/10 | 100% / 100% |
| [Stage 2 comparison](benchmark/stage2/v1.0.0/summary.md) | 300 | 55.3% / 49.3% | 28/100 / 53/100 | 100% / 100% |
| [3B development, all exposed cases](benchmark/stage3b/v1.0.0/development_results.md) | 300 | 73.7% / 59.3% | 59/100 / 86/100 | 81.3% / 71.7% |
| [3C new synthetic validation](benchmark/stage3c/v1.0.0/summary.md) | 200 | 85.5% / 66.5% | 67/67 / 67/67 | 45.5% / 26.0% |
| [Original corpus retrospective](benchmark/original_200/v1.0.0/benchmark_report.md) | 200 | 45.0% / 59.0% | 39/46 / 33/46 | 100% / 100% |
| [3D new logic-based validation](benchmark/stage3d/v1.0.0/validation_report.md) | 200 | 73.0% / 57.5% | 44/67 / 57/67 | 85.5% / 63.0% |
| [3E-C regression on 3D](benchmark/stage3e/safety_patch/v1.0.0/validation_report.md) | 200 | 89.0% / 68.0% | 67/67 / 67/67 | 39.0% / 33.5% |

### Reading the results

- The [original exploratory report](evaluation/approved-live-run/benchmark_report.md) records manual inspection of some cases before splitting. The 40-case comparison was not prospectively blind.
- In 3D, Jev matched more references overall while GPT-4o-mini identified more urgent cases. Aggregate agreement alone misses that trade-off.
- The exploratory run and [Stage 2](benchmark/stage2/v1.0.0/benchmark_report.md) sent every case to review. With no accepted cases, agreement among accepted cases is undefined. The same applies to the retrospective, where v0.1.0 references were scored against a classifier using rubric v0.2.0.
- Stage 3B reused Stage 2 cases. Stage 3C and 3D used different synthetic designs. Do not pool rows, count reused cases as independent observations or interpret the sequence as a learning curve.
- [Stage 3C methodology](benchmark/stage3c/v1.0.0/methodology.md) explains shared templates, nominal intervals, paired comparisons, latency and usage estimates. [Architecture](ARCHITECTURE.md#scoring-and-recorded-artifacts) distinguishes raw choices, final recommendations and accepted decisions.

## Deadline regression and residual errors

[3E-A](benchmark/stage3e/diagnosis/v1.0.0/summary.md) found that all 23 Jev and 10 GPT-4o-mini P1 misses in 3D lacked a correctly extracted urgent date. The models still saw the narratives, so the association does not establish why they chose a lower priority.

[3E-B](benchmark/stage3e/regression/v1.0.0/validation_report.md) recovered 191/191 operative dates on 3D but turned an appointment extension into an application deadline in a supplemental control. Execution stopped with 200 Jev and 59 GPT-4o-mini results persisted. There is no final paired score.

[3E-C](benchmark/stage3e/safety_patch/v1.0.0/validation_report.md) changed task and deadline extraction while preserving the classifier and router. Both providers recovered all 67 P1 references on those same cases. This measures regression performance after inspecting the failures.

[3F-A](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/summary.md) examined 17 Jev P2→P3 disagreements. The audit attributed all 17 primarily to model decisions and found the deciding fact absent from the structured extraction in each. Thirteen cases were clear and four required adjudication. No reference was confirmed wrong. Five P3 recommendations were accepted and twelve went to review.

## Stage 3G final disposition

The [readiness record](benchmark/stage3g/v1.0.0/readiness_report.md) documents reconstruction of 200 prior inputs and 400 routing records. The [new corpus](benchmark/stage3g/v1.0.0/dataset_validation_report.md) passed dataset checks with 67 P1, 66 P2 and 67 P3 references. The [preflight](benchmark/stage3g/v1.0.0/phase_c_preflight.json) verified 47 frozen pipeline hashes. The separate preprocessing checks produced the following results.

| Check | Observed | Required | Outcome |
| --- | ---: | ---: | --- |
| Exact operative-deadline recall | 79/191 (41.4%) | ≥95% | Failed |
| Correct extension linkage | 8/20 (40%) | 20/20 | Failed |
| Urgent-override eligibility agreement | 168/200 (84%) | 200/200 | Failed |
| False-positive operative deadlines | 0/200 | 0 | Passed |
| Unexpected extension links | 0 | 0 | Passed |
| False urgent-override eligibility | 0/200 | 0 | Passed |
| Appointment-extension negative control | Passed | Pass | Passed |
| Processing-extension positive control | Passed | Pass | Passed |

The extractor missed 112 operative deadlines and 12 extension links. It detected 26 of 58 eligible urgent cases, missing 32. That subset explains the all-case override disagreement and had no separate threshold. Wording groups also differed in dates, actions and circumstances, which prevents attributing the differences solely to phrasing.

**Provider requests were zero for each model.** Credentials were also unavailable and exact model access was unverified. The [protocol](benchmark/stage3g/v1.0.0/evaluation_protocol.md) describes planned scoring. The [final report](benchmark/stage3g/v1.0.0/validation_report.md) establishes the stop. No 3G predictions, classification scores, response-based routing, confidence, latency or inference cost measurements exist.

## Limits and reproducibility

All references are provisional. Independent human validation, population prevalence and real-world Medicaid performance remain unestablished. Confidence is uncalibrated. These results cannot establish eligibility or justify unattended triage.

The repository preserves [offline verification paths](ARCHITECTURE.md#offline-verification), including saved predictions and integrity hashes. Two historical snapshot tests require the original checkout. A live response replay is neither required for inspection nor guaranteed to reproduce the original responses.
