# Stage 3D logic-based validation results

Both models used the unchanged Stage 3B pipeline. Synthetic references were assigned from structured facts by Python under rubric v0.2.0. The cases are balanced by design and have no independent human validation. The experiment evaluates agreement with those synthetic references.

| Metric | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Completed | 200/200 | 200/200 |
| Raw P1 recall | 44/67 (65.7%) | 57/67 (85.1%) |
| Raw P1 precision | 88.0% | 78.1% |
| Raw agreement | 73.0% | 57.5% |
| Raw macro F1 | 0.731 | 0.486 |
| Final agreement | 73.0% | 57.5% |
| Final P1 recall | 65.7% | 85.1% |
| Overrides | 0 | 0 |
| Human review | 171/200 (85.5%) | 126/200 (63.0%) |
| Accepted coverage | 29/200 (14.5%) | 74/200 (37.0%) |
| Accepted agreement | 96.6% | 60.8% |
| Incorrect accepted | 1 | 29 |
| Median / p95 latency | 253 / 320 ms | 2035 / 3379 ms |
| Estimated API cost | $0.07237 | $0.11594 |

Wall time 150.0 seconds. Shared preprocessing 71.6 ms. Costs use the public rates inherited from Stage 3B and the recorded usage.

![Confusion matrices](confusion_matrices.png)

## jev-1.14.0

Raw P1→P2 **12** and P1→P3 **11**. Raw P2→P3 **12**. Of 0 overrides, 0 disagreed with the synthetic reference. All three cases were correctly classified in **28/66** contrast groups.

Errors **0**, retries **0**, unattempted **0**. Input/output tokens **1,723,208 / 47,322**.

| Reference | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 88.0% | 65.7% | 75.2% |
| P2_PRIORITY | 66.2% | 74.2% | 70.0% |
| P3_ROUTINE | 69.7% | 79.1% | 74.1% |

Stage 3C raw P1 recall **100.0%**, overall agreement **85.5%**, macro F1 **0.844** and review **45.5%**.

## gpt-4o-mini-2024-07-18

Raw P1→P2 **10** and P1→P3 **0**. Raw P2→P3 **0**. Of 0 overrides, 0 disagreed with the synthetic reference. All three cases were correctly classified in **2/66** contrast groups.

Errors **0**, retries **0**, unattempted **0**. Input/output tokens **687,426 / 21,379**.

| Reference | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 78.1% | 85.1% | 81.4% |
| P2_PRIORITY | 44.8% | 84.8% | 58.6% |
| P3_ROUTINE | 100.0% | 3.0% | 5.8% |

Stage 3C raw P1 recall **100.0%**, overall agreement **66.5%**, macro F1 **0.578** and review **26.0%**.

## Wording and extraction

| Wording | Cases | Tasks extracted | Dates extracted | Jev correct | LLM correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| action_date | 67 | 0 | 0 | 35 | 36 |
| agency | 66 | 66 | 40 | 53 | 41 |
| by_date | 67 | 67 | 11 | 58 | 38 |

Wording was balanced within the matched priority groups. Families and case mixes can differ across wording buckets. This is an extraction sensitivity breakdown. Differences from Stage 3C reflect different cases under the same pipeline. Matched synthetic variants are dependent observations.

[Metrics](metrics.json) · [Disagreements](disagreements.csv) · [Dataset checks](dataset_quality_report.md)
