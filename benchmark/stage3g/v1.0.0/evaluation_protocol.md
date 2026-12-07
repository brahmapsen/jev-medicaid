# Stage 3G evaluation protocol

## Dataset and approvals

The owner approved a separate Python generator for Phase B. The target was 200 synthetic Maryland Medicaid application and renewal cases with the Stage 3D allocation of 67 P1, 66 P2 and 67 P3. Use reserved seed 2026120603 and the [Stage 3G generator](generator.py), leaving the [Stage 3D generator](../../stage3d/v1.0.0/generator.py#L163) intact. Apply the original validation criteria for unique IDs, valid structures, priority and scenario distributions, deadline and policy evidence, reference reproduction, and exact and masked near-duplicate overlap, including comparison against Stage 3D. Stop on a validation failure and preserve the evidence. The [validation report](dataset_validation_report.md) and [manifest](manifest.json) record the approved generation method and the frozen release.

## Inference and stop conditions

After dataset approval and confirmation of provider access, run one paired pass with Stage 3E-C preprocessing and Stage 3B classification and routing. Preserve Jev's request `jev-1.14.0` and the historical GPT request alias `gpt-4o-mini` with required returned snapshot `gpt-4o-mini-2024-07-18`. Each provider receives identical narrative, assessment date, extracted facts and policy findings. Keep case labels and generator-only metadata in the evaluation layer.

Use zero SDK retries and at most three application attempts on HTTP 429 or 503, waiting two and four seconds between those attempts. Preserve checkpoints and attempt metadata. The inherited readiness gate checks the appointment-extension negative control and the valid processing-extension counterpart, and guards against false operative deadlines, unexpected extensions and false urgency. Stop on a failed required gate, input integrity or reference leakage, unavailable or unexpected model, or an initial HTTP 401, 403 or 404. Preserve partial results. Never resubmit successful predictions to improve results.

## Scoring and reporting

For each provider, report completed and failed cases, raw agreement and macro F1, per-class precision, recall and F1, confusion matrices, P1 misses and P1-to-P2, P1-to-P3 and P2-to-P3 counts. Retain final pipeline and accepted priorities separately. Use all 200 frozen cases for coverage and overall agreement, with missing results explicit. Use class support for recall and predicted class totals for precision.

Report confidence coverage at ≥0.85, agreement within that subset and high-confidence disagreements by priority. Report acceptance coverage, agreement within accepted cases, and human-review routing separately. Confidence comes from each provider and calibration has not been established. Report median, mean, p90 and p95 client latency over attempted cases, failures and retries, total estimated known-usage cost and cost per 1,000 cases with usage coverage explicit. Use the frozen historical rates for comparison and retain counts behind all percentages.

Report Stage 3D as a first-pass synthetic evaluation, Stage 3E-C as a same-case regression, and Stage 3G as a separate held-out synthetic evaluation only if its corpus passes validation. Reference labels are provisional, generator-derived and rubric-based. Independent human labeling and real-world performance evidence are absent. The task is caseworker review prioritization. Medicaid eligibility decisions are outside scope.
