# Stage 3G final report — stopped before inference

**Final disposition: stopped held-out evaluation due to preprocessing safety-gate failure.** The frozen Stage 3E-C pipeline was checked against the newly generated Stage 3G corpus. The prespecified deadline gate failed, so execution stopped before either provider received a request.

## Pipeline freeze and integrity

The Phase A freeze records commit `3a4fe341b91d1ffc9523caddb9f1128b23abcc80`, the Python environment, and 47 file hashes. It preserves extractor v1.1.0, rubric v0.2.0, the policy catalog, prompts, schemas, model settings, 0.85 confidence thresholds, and review routing. The expected returned models were `jev-1.14.0` and `gpt-4o-mini-2024-07-18`. Phase A reconstructed all **200/200** historical Stage 3E-C inputs and **400/400** historical routing records. All **86** targeted offline tests passed. Phase C verified all **47** pipeline file hashes and the frozen dataset and pipeline-manifest hashes before the gate. [Pipeline freeze](frozen_pipeline_manifest.json) · [Readiness report](readiness_report.md) · [Preflight record](phase_c_preflight.json)

## Dataset generation and validation

A separate Python generator used seed `2026120603` to generate 200 new synthetic narratives in one attempt. It reused Stage 3D's matched-case design, with seeded variation in clock dates, pending actions, circumstances, and wording. The frozen policy and rubric functions assigned provisional references from structured facts. All 200 cases passed the dataset checks, with **67 P1, 66 P2, and 67 P3**, **24 applications and 176 renewals**, and **66 matched three-case groups** plus two additional cases. The scenario-tag counts and primary rubric-criterion counts match Stage 3D.

The overlap audit found zero prior ID collisions, exact normalized narrative duplicates, exact pending-action matches, or reused family IDs. The highest masked narrative similarity was **0.2500** across **252,000** comparisons, and the highest masked pending-action similarity was **0.214286** across **246,000** comparisons. Both had zero flags at the existing **0.45** threshold. Offline payload checks found no reference-label or generator-metadata leakage. [Generator](generator.py) · [Dataset manifest](manifest.json) · [Dataset validation report](dataset_validation_report.md)

## Observed preprocessing results

| Safety check | Observed | Required | Outcome |
| --- | ---: | ---: | --- |
| Exact operative-deadline recall | 79/191 (41.4%) | ≥95% | Failed |
| Correct extension linkage | 8/20 (40.0%) | 20/20 | Failed |
| Agreement on deadline-based urgent-override eligibility | 168/200 (84.0%) | 200/200 | Failed |
| False-positive operative deadlines | 0/200 | 0 | Passed |
| Unexpected extension links | 0 | 0 | Passed |
| False urgent-override eligibility | 0/200 | 0 | Passed |
| Historical appointment-extension negative control | Passed | Pass | Passed |
| Historical processing-extension positive control | Passed | Pass | Passed |

The extractor missed **112** reference operative deadlines, **12** reference extension links, and **32** of the **58** cases eligible for a deadline-based urgent override. Urgent eligibility detected **26/58 (44.8%)** is a component of the all-case override gate. It has no separate threshold.

| Wording | Cases | Correct operative deadlines | Correct extension links | Urgent eligibility detected | Override eligibility agreement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current action date | 67 | 8/64 | 3/6 | 3/19 | 51/67 |
| Agency notice | 66 | 7/63 | 3/6 | 3/19 | 50/66 |
| Completed by | 67 | 64/64 | 2/8 | 20/20 | 67/67 |
| All cases | 200 | 79/191 | 8/20 | 26/58 | 168/200 |

All three wording groups had zero false-positive operative deadlines, unexpected extension links, and false urgency. The wording breakdown describes these fixtures. It does not isolate the effects of wording from changes in dates, action descriptions, and case circumstances. [Phase C preflight record](phase_c_preflight.json)

## Provider status and interpretation

Neither Jev nor GPT-4o-mini credentials were available to the runners. This was an additional preflight blocker. Exact model access was unverified. **Provider requests: 0 Jev, 0 GPT-4o-mini.** Stage 3G has no model predictions, scores, confidence statistics, routing outcomes from provider responses, latency measurements, or inference costs.

These results show that the frozen deadline preprocessing was less reliable on these new cases than on the Stage 3D regression cases. In a product that relies on deadline-based overrides, missing an operative date can prevent a case from qualifying for that safeguard. This preflight cannot show whether either model would have identified urgency from the narrative, or how often human review would have caught a miss. For future product development, the observed failure groups provide concrete requirements for validating task linkage and extension handling across varied wording before relying on automated urgency safeguards.

All cases are synthetic and use generator-derived rubric references. Independent human labeling and real-world Medicaid operational performance have not been established. The benchmark addresses caseworker prioritization. Eligibility decisions are outside scope.
