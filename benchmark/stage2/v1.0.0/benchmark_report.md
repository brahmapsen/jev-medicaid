# CoverageSignal AI Stage 2 benchmark report

Reference priorities were generated programmatically using a deterministic P1/P2/P3 rubric applied to structured synthetic case facts. Reported classification metrics measure agreement with these reference labels, not agreement with independently assigned human labels.

| Metric | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Completed classifications | 300/300 | 300/300 |
| P1 recall | 28/100 (28.0%) | 53/100 (53.0%) |
| Overall reference agreement | 166/300 (55.3%) | 148/300 (49.3%) |
| Macro F1 | 0.544 | 0.445 |
| High-confidence coverage | 99/300 (33.0%) | 95/300 (31.7%) |
| Median latency | 284 ms | 1,273 ms |
| Estimated cost of known usage | $0.09472 | $0.13597 |
| Estimated cost per 1,000 | $0.31574 | $0.45324 |

Jev confidence and the LLM’s uncalibrated self-reported confidence have different meanings. Cost estimates use reported token usage and public rates. Billed costs were unavailable.

The cases are synthetic and artificially balanced. Reference labels are pending independent human validation. The comparison does not establish real-world Medicaid eligibility accuracy. Unresolved policy questions remain outside the validated scope.

Total wall time for recorded execution sessions was 130.5 seconds. Combined estimated cost of known usage was $0.23069.

![Confusion matrices](confusion_matrices.png)

## Jev

Requested model `jev-1.14.0`. Returned model IDs jev-1.14.0.

- True P1 routed as P1 **28/100**. Routed as P2 **72/100**, as P3 **0/100**, and without a prediction **0/100**.
- True P1 routed for human review **100/100**. Accepted at a lower priority **0/100**.
- Raw disagreements **134** (44.7% of all cases). API or response failures **0** (0.0%). Unattempted **0** (0.0%).
- Human review **300/300** (100.0%). Successful model choices with abstention **201/300** (67.0%). Agreement among **0** accepted cases was **Unavailable**.
- P95 latency **374 ms**. Retries **0**. Cost could be estimated for **300/300** cases.

| Priority | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 73.7% | 28.0% | 40.6% |
| P2_PRIORITY | 41.9% | 88.0% | 56.8% |
| P3_ROUTINE | 96.2% | 50.0% | 65.8% |

| Scenario type | Raw disagreements | Cases | Rate |
| --- | ---: | ---: | ---: |
| application renewal deadlines | 134 | 300 | 44.7% |
| childcare caregiving | 41 | 88 | 46.6% |
| health access | 21 | 50 | 42.0% |
| household composition | 45 | 111 | 40.5% |
| housing instability | 39 | 75 | 52.0% |
| income changes verification | 55 | 126 | 43.7% |
| work exceptions exemptions | 27 | 74 | 36.5% |
| work status reporting | 54 | 124 | 43.5% |

Scenarios overlap because the cases are multi-factor. See [metrics.json](metrics.json) for incomplete case IDs and detailed counts.

## GPT-4o-mini

Requested model `gpt-4o-mini`. Returned model IDs gpt-4o-mini-2024-07-18.

- True P1 routed as P1 **53/100**. Routed as P2 **47/100**, as P3 **0/100**, and without a prediction **0/100**.
- True P1 routed for human review **100/100**. Accepted at a lower priority **0/100**.
- Raw disagreements **152** (50.7% of all cases). API or response failures **0** (0.0%). Unattempted **0** (0.0%).
- Human review **300/300** (100.0%). Successful model choices with abstention **205/300** (68.3%). Agreement among **0** accepted cases was **Unavailable**.
- P95 latency **1,601 ms**. Retries **0**. Cost could be estimated for **300/300** cases.

| Priority | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 67.9% | 53.0% | 59.6% |
| P2_PRIORITY | 39.8% | 84.0% | 54.0% |
| P3_ROUTINE | 100.0% | 11.0% | 19.8% |

| Scenario type | Raw disagreements | Cases | Rate |
| --- | ---: | ---: | ---: |
| application renewal deadlines | 152 | 300 | 50.7% |
| childcare caregiving | 49 | 88 | 55.7% |
| health access | 26 | 50 | 52.0% |
| household composition | 51 | 111 | 45.9% |
| housing instability | 41 | 75 | 54.7% |
| income changes verification | 61 | 126 | 48.4% |
| work exceptions exemptions | 39 | 74 | 52.7% |
| work status reporting | 56 | 124 | 45.2% |

Scenarios overlap because the cases are multi-factor. See [metrics.json](metrics.json) for incomplete case IDs and detailed counts.
