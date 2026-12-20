# Research goals and scope

The [published benchmark](README.md#publication) asks how closely Jev and GPT-4o-mini prioritize synthetic Maryland Medicaid application and renewal narratives according to a caseworker rubric. The unit of evaluation is a case awaiting review. A priority describes how soon a caseworker should look at the case.

## Original comparison

- Measure each provider's agreement with the same provisional reference priorities.
- Identify urgent cases missed by each provider, distinguishing P1→P2 from P1→P3.
- Examine how often a prediction is available, how often it goes to review and how often it can be accepted under the experimental routing rules.
- Record operational measurements such as latency and estimated cost where provider usage was available.

The [exploratory evaluation](evaluation/README.md) and [Stage 2 methodology](benchmark/stage2/v1.0.0/methodology.md) define their respective comparisons.

## Classification task

| Priority | Caseworker interpretation |
| --- | --- |
| P1 — Urgent | A supported near-term or overdue coverage-critical action, current coverage gap or time-critical access barrier needs attention. |
| P2 — Priority | An approaching deadline, material barrier or outstanding required correction needs attention. |
| P3 — Routine | Ordinary pending work can follow routine handling. |

Use the [frozen rubric v0.2.0](benchmark/stage1e/v1.0.0/frozen/rubric.md) for the full criteria. The [original rubric](rubric.md) belongs to the earlier dataset. A special-review reason is separate from priority. The router may also require review because evidence is ambiguous or confidence is low.

## Questions introduced by later experiments

1. Did both providers receive comparable case evidence? The [3A audit](benchmark/stage3a/v1.0.0/audit_report.md) reconstructed inputs up to the provider wrappers.
2. Could shared narrative extraction and explicit safety routing help identify urgent work? [3B](benchmark/stage3b/v1.0.0/pipeline_design.md) introduced that pipeline.
3. How did the frozen pipeline behave on separately generated cases? [3C](benchmark/stage3c/v1.0.0/methodology.md) and [3D](benchmark/stage3d/v1.0.0/dataset_quality_report.md) used different synthetic designs.
4. Which deadlines and corrections were missed? [3E](benchmark/stage3e/diagnosis/v1.0.0/summary.md) examined clocks and [3F](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/summary.md) examined lower-priority errors.
5. Did the patched extractor meet the safety requirements on new cases? [3G](benchmark/stage3g/v1.0.0/validation_report.md) answered this before any inference.

## What the project delivered

The releases preserve synthetic cases, rubric versions, generator-derived references, review materials, provider instructions, predictions and stage-specific scoring. The [historical roadmap](PLANS.md) connects the releases. The [architecture](ARCHITECTURE.md) explains the evidence boundaries. The [decision records](DECISIONS.md) trace changes to their sources.

The project also established a limit of the deadline safeguard. Success on the regression cases did not carry over to the final held-out preprocessing checks. The [final status](STATUS.md) records the completed comparisons and the safety stop.

## Limits and non-goals

- The synthetic cohorts cannot establish queue prevalence, accuracy on real beneficiary records or readiness for production.
- Programmatic references support repeatable comparisons. Independent labeling and adjudication remain incomplete. Review templates alone supply no independent validation.
- The frozen policy catalog reflects a particular observation date. This benchmark does not provide current policy advice, Medicaid eligibility decisions, autonomous benefits administration or clinical decisions.
- Cohorts, prompts and evidence changed across experiments. The comparisons do not establish universal model superiority.

The research program is complete. Recommendations in diagnostic reports describe possible further work outside this published benchmark.
