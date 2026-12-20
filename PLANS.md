# Historical research roadmap and completed milestones

This is a retrospective of the [completed benchmark](STATUS.md). The sequence follows dependencies between releases. The reports supply experimental history that predates the first Git commit. References to approvals, proposed fixes or planned runs in those documents describe their status at the time.

## Reading the stage names

The early application documents and the later benchmark releases reuse numbers. Use the directory and dataset to identify the experiment. In particular, the early classifier's “Stage 2” and the comparative benchmark's “Stage 2” are different milestones. The [historical Stage 4](docs/stage-4-results.md) tested document classification and follow-up suggestions separately from priority triage.

## Original work and exploratory comparison

| Milestone | Purpose and recorded outcome |
| --- | --- |
| [Original dataset](datasets/maryland_magi_adults/README.md) | Established 200 synthetic cases with [rubric v0.1.0](rubric.md) and provisional labels. |
| [Early Stage 2](docs/priority-stage2-results.md) | Implemented the isolated Jev priority classifier and batch safeguards. The [classifier guide](docs/priority-classifier.md) describes the application as it existed then. |
| [Early Stage 3](docs/priority-stage3-results.md) | Added paired evaluation. The [approved comparison](docs/priority-stage3-live-results.md) supersedes the pending-approval text. Both providers processed the same 40 cases. |
| [Earlier held-out release](benchmark/held_out/v1.0.0/README.md) | Froze a separate 300-case dataset with review materials. This release records no inference. |

The [evaluation guide](evaluation/README.md) distinguishes live smoke checks, mock fixtures and the approved split. The root evaluation results and approved archive describe the same comparison.

## Rubric and comparative benchmark

| Milestone | Purpose and recorded outcome |
| --- | --- |
| [1D development](benchmark/stage1d/v0.2.0/README.md) | The [audit](docs/priority-stage1d-audit.md) informed rubric v0.2.0 and 30 authored multifactor cases. Earlier examples were preserved. |
| [1E freeze](benchmark/stage1e/v1.0.0/README.md) | Froze a distinct 300-case corpus, 90 blinded review rows and two candidate input configurations. The release README describes the moment of freeze. |
| [Stage 2 comparison](benchmark/stage2/v1.0.0/methodology.md) | Evaluated the 1E cases with an adaptation of Arm B. Both providers received scoped policy findings without hidden case clocks. [Results](benchmark/stage2/v1.0.0/summary.md) |
| [3A audit](benchmark/stage3a/v1.0.0/audit_report.md) | Reconstructed Stage 2 inputs and analyzed [errors](benchmark/stage3a/v1.0.0/error_analysis.md) and [routing](benchmark/stage3a/v1.0.0/routing_analysis.md). |
| [3B development](benchmark/stage3b/v1.0.0/development_results.md) | Introduced [shared extraction and routing](benchmark/stage3b/v1.0.0/pipeline_design.md). All cases had appeared in Stage 2, including the internal check subset. |

## Branches from the frozen 3B pipeline

- **[3C validation](benchmark/stage3c/v1.0.0/validation_report.md)** used 200 new cases from 16 scenario families. The [methodology](benchmark/stage3c/v1.0.0/methodology.md) records the freeze and template dependence.
- **[Original 200 retrospective](benchmark/original_200/v1.0.0/benchmark_report.md)** applied 3B to the entire earlier corpus, including previously evaluated cases. The classifier used v0.2.0 while references retained v0.1.0.
- **[3D validation](benchmark/stage3d/v1.0.0/validation_report.md)** used 200 new cases with [controlled contrasts](benchmark/stage3d/v1.0.0/dataset_quality_report.md). Its saved outputs and cases supplied the deadline investigation.

## Deadline extraction and error analysis

| Milestone | Purpose and recorded outcome |
| --- | --- |
| [3E-A diagnosis](benchmark/stage3e/diagnosis/v1.0.0/root_cause_report.md) | Compared extracted deadlines with structured 3D clocks and identified wording and task-linking failures. |
| [3E-B regression](benchmark/stage3e/regression/v1.0.0/validation_report.md) | A supplemental appointment-extension control produced false urgency during live execution. The run stopped with partial paired evidence. |
| [3E-C safety patch](benchmark/stage3e/safety_patch/v1.0.0/validation_report.md) | Revised task linkage and reran the same 3D cases. This completed regression supplied the next freeze. |
| [3F-A diagnosis](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/summary.md) | Inspected saved 3E-C Jev P2→P3 disagreements and routing. The recommendations were not implemented in this stage. |

## Stage 3G and publication

1. **[Phase A](benchmark/stage3g/v1.0.0/readiness_report.md)** froze the 3E-C pipeline at commit `3a4fe34` and checked prior evidence and routing.
2. **[Phase B](benchmark/stage3g/v1.0.0/dataset_validation_report.md)** generated and validated 200 separate held-out cases using the 3D design with varied dates, actions and wording.
3. **[Phase C](benchmark/stage3g/v1.0.0/phase_c_preflight.json)** failed the deadline safety gate. The [final report](benchmark/stage3g/v1.0.0/validation_report.md) closes the evaluation before any provider calls. The [protocol](benchmark/stage3g/v1.0.0/evaluation_protocol.md) records what was planned.
4. The [publication link](README.md#publication) identifies Eventum Jev Builds Entry 010. The current [results summary](STATUS.md) preserves the distinction between the last completed paired regression and the final held-out stop.

## Git provenance

Inspect any entry locally with `git show --stat <commit>`. Dates below are Git author dates. They do not date the underlying experiments.

| Commit | Date | Repository change |
| --- | --- | --- |
| `b9416b7` | 2026-11-28 | Initial application and benchmark snapshot, including earlier experimental artifacts |
| `1fa2f22` | 2026-12-04 | Documentation and cleanup |
| `a60188c` | 2026-12-04 | Redundant documentation removed |
| `d7c7d2f` | 2026-12-04 | Documentation update and cleanup |
| `1e7be32` | 2026-12-06 | Standalone benchmark consolidation and MIT license |
| `3a4fe34` | 2026-12-06 | Documentation update and base snapshot for the 3G freeze |
| `cf0449f` | 2026-12-06 | Stage 3G held-out artifacts and safety stop |
| `ea9875e` | 2026-12-15 | Publication link added |

See [Decisions](DECISIONS.md) for methodological trade-offs and [Architecture](ARCHITECTURE.md) for implementation dependencies.
