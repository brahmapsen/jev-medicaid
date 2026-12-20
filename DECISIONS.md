# Technical and methodological decisions

These retrospective IDs organize the evidence. They do not imply that formal decision records existed during development. Each entry describes a recorded choice and its implications. Where the evidence establishes only behavior, no author motive is inferred.

| Records | Topic |
| --- | --- |
| [D01–D06](#scope-and-reference-data) | Scope, review and releases |
| [D07–D13](#comparison-and-routing) | Comparable evidence, provider contracts and safeguards |
| [D14–D21](#validation-and-stopping-conditions) | Validation, diagnosis and safety stops |
| [D22–D23](#repository-maintenance) | Standalone benchmark and historical replay |

## Scope and reference data

### D01 — Use synthetic Maryland cases

The [original dataset](datasets/maryland_magi_adults/README.md) provides fictional applications and renewals with inspectable case facts. The [exploratory report](evaluation/benchmark_report.md) identifies repetitive templates and incomplete coverage. The design supports controlled comparisons but cannot estimate beneficiary population prevalence.

### D02 — Classify caseworker priority

The [rubric](benchmark/stage1e/v1.0.0/frozen/rubric.md) assigns P1, P2 or P3 according to evidence of action urgency, barriers and routine pending work. The labels express review priority and carry no eligibility determination.

### D03 — Keep special review separate

The [1D audit](docs/priority-stage1d-audit.md) preserves the priority bands and separate special-review flag. The [prediction contract](app/schemas/priority_prediction.py) allows a choice to be recorded while withholding automatic acceptance. Scoring must therefore distinguish choices from accepted routes.

### D04 — Derive provisional references from structured facts

[Stage 1D construction](scripts/generate_stage1d_development.py) and [1E release materials](benchmark/stage1e/v1.0.0/README.md) preserve the rules and facts behind labels. This permits consistency checks. Independent human agreement requires separate reviewer evidence.

### D05 — Version the rubric clarification

The [audit](docs/priority-stage1d-audit.md) identified ambiguity around applicability, competing clocks and barriers. The [1D package](benchmark/stage1d/v0.2.0/README.md) introduced v0.2.0 and retained the original examples. The [retrospective](benchmark/original_200/v1.0.0/benchmark_report.md) consequently spans two rubric versions.

### D06 — Freeze release inputs

The [1E manifest](benchmark/stage1e/v1.0.0/manifest.json) and [3B freeze](benchmark/stage3b/v1.0.0/frozen_manifest.json) identify software and configuration inputs by digest. A freeze makes drift detectable. It can also bind historical replay to files superseded in the current checkout.

## Comparison and routing

### D07 — Compare providers on common case evidence

[Stage 2](benchmark/stage2/v1.0.0/methodology.md) adapted Arm B to supply narrative, assessment date and scoped policy findings to both providers. Hidden case clocks were excluded. [3A](benchmark/stage3a/v1.0.0/audit_report.md) verified the inputs before wrapping, leaving actual wire serialization unverified.

### D08 — Retain native provider response contracts

[3B](benchmark/stage3b/v1.0.0/pipeline_design.md) uses separate Jev Choice answers and a strict GPT JSON response. Jev's selected criterion supports a constructed rationale while GPT generates text. The rationale fields have different origins even when priorities are comparable.

### D09 — Keep reference information local

The [3B input boundary](benchmark/stage3b/v1.0.0/pipeline_design.md) keeps private facts, labels and generator rationales out of evidence construction. The [3G checks](benchmark/stage3g/v1.0.0/dataset_validation_report.md) inspected payloads for leakage. Structured clocks can evaluate extraction locally without supplying answers to providers.

### D10 — Extract task and deadline evidence

Following [3A recommendations](benchmark/stage3a/v1.0.0/recommendations.md), [3B](benchmark/stage3b_pipeline.py) attached evidence spans and uncertainty to extracted facts. Requiring a supported task link limits unsupported dates but can miss legitimate deadlines expressed in unfamiliar wording.

### D11 — Preserve raw, final and accepted priorities

The [3B report implementation](benchmark/stage3b_report.py) and [3C methodology](benchmark/stage3c/v1.0.0/methodology.md) separate model choices from deterministic interventions and automatic acceptance. Agreement on accepted cases needs the coverage denominator alongside it.

### D12 — Apply review safeguards

The [1E configuration](benchmark/stage1e/v1.0.0/README.md) records the experimental 0.85 threshold. [3B routing](benchmark/stage3b/v1.0.0/routing_analysis.md) adds evidence and criterion checks. The cutoff is uncalibrated. The repository does not establish 0.85 as an optimal threshold.

### D13 — Escalate supported urgent deadlines

The [router](benchmark/stage3b_pipeline.py) raises P2 or P3 to P1 when the operative deadline is overdue or within seven calendar days and requires review. [3E-A](benchmark/stage3e/diagnosis/v1.0.0/summary.md) showed that a missed date can prevent the safeguard from firing.

## Validation and stopping conditions

### D14 — Evaluate the frozen pipeline on new cases

The [3B internal check](benchmark/stage3b/v1.0.0/development_results.md) reused exposed cases. [3C](benchmark/stage3c/v1.0.0/methodology.md) used new scenario families and [3D](benchmark/stage3d/v1.0.0/dataset_quality_report.md) used matched contrasts. Shared templates limit statistical independence.

### D15 — Diagnose deadline misses against case facts

[3E-A](benchmark/stage3e/diagnosis/v1.0.0/root_cause_report.md) traced dates and task links across wording groups before extractor changes. The analysis explains unavailable override evidence without establishing the cause of each raw model choice.

### D16 — Stop 3E-B on false urgency

The [negative control](benchmark/stage3e/regression/v1.0.0/safety_stop.json) showed that an appointment extension could create an unsupported application deadline. The [run stopped during execution](benchmark/stage3e/regression/v1.0.0/validation_report.md) despite successful date recovery on the regression corpus. Partial records remain available.

### D17 — Restrict the patch to task and deadline extraction

The [safe extractor](benchmark/stage3e_safe_extractor.py) and [paired controls](tests/test_stage3e_safety_patch.py) distinguish irrelevant extensions from supported changes to the same task. [3E-C](benchmark/stage3e/safety_patch/v1.0.0/validation_report.md) retained the other pipeline components and 3D cases. Its gains are same-case regression evidence.

### D18 — Diagnose saved P2→P3 errors

[3F-A](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/summary.md) reviewed saved narratives, extracted evidence and routing. It identified missing structured facts alongside model errors. [Proposed fixes](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/recommended_fixes.md) remain recommendations.

### D19 — Freeze 3E-C before held-out evaluation

[3G readiness](benchmark/stage3g/v1.0.0/readiness_report.md) reconstructed the historical inputs and routing before testing a separately generated corpus. The [manifest](benchmark/stage3g/v1.0.0/frozen_pipeline_manifest.json) fixes the candidate to preserve the evaluation boundary.

### D20 — Gate preprocessing before provider calls

The [protocol](benchmark/stage3g/v1.0.0/evaluation_protocol.md) carries forward both extension controls and deadline checks. The [preflight](benchmark/stage3g/v1.0.0/phase_c_preflight.json) measures the evidence available to the urgency safeguard independently of provider choices.

### D21 — Close 3G at the failed gate

The [final report](benchmark/stage3g/v1.0.0/validation_report.md) records failures in exact deadlines, extension links and override eligibility agreement. Passing the historical controls was insufficient. Credentials were also unavailable. Zero requests means no held-out model comparison can be inferred.

## Repository maintenance

### D22 — Preserve a standalone benchmark

Commit `1e7be32` removed application infrastructure and added the [MIT license](LICENSE). The [current setup](README.md#setup-and-offline-analysis) requires no database or API server. Earlier application references in [classifier documentation](docs/priority-classifier.md) describe a historical environment.

### D23 — Preserve historical replay assertions

The [pytest configuration](pyproject.toml) excludes two snapshot tests by default. The [README](README.md#setup-and-offline-analysis) explains the settings and lockfile mismatch. Keeping the original assertions preserves release history while requiring a separate checkout for those reconstructions.

See [Architecture](ARCHITECTURE.md) for current implementation paths, [Plans](PLANS.md) for chronology and [Status](STATUS.md) for recorded outcomes.
