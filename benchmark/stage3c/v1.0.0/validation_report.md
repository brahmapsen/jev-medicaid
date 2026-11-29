# Stage 3C validation report

Reference priorities were assigned programmatically using a deterministic P1/P2/P3 rubric applied to structured synthetic case facts. These validation results measure agreement with synthetic reference labels, not agreement with independently assigned human labels or real-world Medicaid eligibility accuracy.

The 200-case dataset is approximately balanced by design and does not represent real Medicaid caseworker queues.

| Metric | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Completed classifications | 200/200 | 200/200 |
| Raw P1 recall | 67/67 (100.0%) | 67/67 (100.0%) |
| Raw P1 precision | 94.4% | 94.4% |
| Raw agreement | 171/200 (85.5%) | 133/200 (66.5%) |
| Raw macro F1 | 0.844 | 0.578 |
| Final P1 recall | 67/67 (100.0%) | 67/67 (100.0%) |
| Final P1 precision | 94.4% | 94.4% |
| Final agreement | 171/200 (85.5%) | 133/200 (66.5%) |
| Final macro F1 | 0.844 | 0.578 |
| Human review | 91/200 (45.5%) | 52/200 (26.0%) |
| Accepted coverage | 109/200 (54.5%) | 148/200 (74.0%) |
| Accepted agreement | 100.0% (n=109) | 72.3% (n=148) |
| Median latency | 246 ms | 1799 ms |
| Estimated API cost | $0.07694 | $0.12898 |

Stage 3B was development on previously evaluated cases. Stage 3C uses newly generated, frozen cases. A difference between stages may reflect differences in cases and does not establish a causal improvement.

Wall time 125.7 s. Shared extraction and policy selection used 114.8 ms across 200 payloads.

![Raw and final confusion matrices](confusion_matrices.png)

## Jev

Frozen returned model `jev-1.14.0`. Stage 3B raw P1 recall 59.0% and raw agreement 73.7%. Stage 3B review 81.3% and accepted agreement 100.0% (n=56).

- Raw P1 recall 95% Wilson interval **94.6%–100.0%**. Raw overall agreement interval **80.0%–89.7%**.
- Raw P1→P2 **0** and P1→P3 **0**. Final P1→P2 **0** and P1→P3 **0**.
- Overrides **0**. Correct against the synthetic reference **0**. Incorrect against the synthetic reference **0**. Incorrect accepted P1 downgrades **0**.
- Raw confidence ≥0.85 **73.0%**. The providers’ confidence scales have different meanings.
- P95 model request latency with retry waits **433.59178105383745 ms**. Input/output tokens **1,831,850 / 46,999**.
- Estimated cost per 1,000 **0.38468850000000004 USD**. API or response errors **0**. Retries **0**. Missing checkpoints **0**.

| Reference class | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 94.4% | 100.0% | 97.1% |
| P2_PRIORITY | 100.0% | 56.1% | 71.8% |
| P3_ROUTINE | 72.8% | 100.0% | 84.3% |

| Scenario tag | Cases | Raw disagreements | Final disagreements |
| --- | ---: | ---: | ---: |
| application renewal deadlines | 200 | 29 | 29 |
| childcare caregiving | 50 | 6 | 6 |
| health access | 50 | 10 | 10 |
| household composition | 63 | 5 | 5 |
| housing instability | 37 | 4 | 4 |
| income changes verification | 75 | 11 | 11 |
| work exceptions exemptions | 24 | 4 | 4 |
| work status reporting | 76 | 18 | 18 |

## GPT-4o-mini

Frozen returned model `gpt-4o-mini-2024-07-18`. Stage 3B raw P1 recall 86.0% and raw agreement 59.3%. Stage 3B review 71.7% and accepted agreement 78.8% (n=85).

- Raw P1 recall 95% Wilson interval **94.6%–100.0%**. Raw overall agreement interval **59.7%–72.7%**.
- Raw P1→P2 **0** and P1→P3 **0**. Final P1→P2 **0** and P1→P3 **0**.
- Overrides **0**. Correct against the synthetic reference **0**. Incorrect against the synthetic reference **0**. Incorrect accepted P1 downgrades **0**.
- Raw confidence ≥0.85 **75.5%**. The providers’ confidence scales have different meanings.
- P95 model request latency with retry waits **2287.2341685477295 ms**. Input/output tokens **775,468 / 21,104**.
- Estimated cost per 1,000 **0.644913 USD**. API or response errors **0**. Retries **0**. Missing checkpoints **0**.

| Reference class | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 94.4% | 100.0% | 97.1% |
| P2_PRIORITY | 49.6% | 93.9% | 64.9% |
| P3_ROUTINE | 100.0% | 6.0% | 11.3% |

| Scenario tag | Cases | Raw disagreements | Final disagreements |
| --- | ---: | ---: | ---: |
| application renewal deadlines | 200 | 67 | 67 |
| childcare caregiving | 50 | 18 | 18 |
| health access | 50 | 21 | 21 |
| household composition | 63 | 22 | 22 |
| housing instability | 37 | 12 | 12 |
| income changes verification | 75 | 24 | 24 |
| work exceptions exemptions | 24 | 4 | 4 |
| work status reporting | 76 | 24 | 24 |

## Paired comparisons

| Decision and cohort | Both correct | Jev only | GPT-4o-mini only | Both wrong | Exact McNemar p |
| --- | ---: | ---: | ---: | ---: | ---: |
| raw_all | 108 | 63 | 25 | 4 | 6.27e-05 |
| raw_p1 | 67 | 0 | 0 | 0 | 1 |
| final_all | 108 | 63 | 25 | 4 | 6.27e-05 |
| final_p1 | 67 | 0 | 0 | 0 | 1 |

Wilson and exact McNemar results are nominal case-level summaries. Cases share templates. The intervals and p-values do not adjust for within-family dependence or multiple comparisons.

## Error analysis

Both models missed 0 P1 references in raw choices and 0 after deterministic checks. Deadline extraction outcomes were {'matches_structured': 200}. A case can contain a complete deadline in its narrative that the frozen extractor leaves unresolved.

- Jev false p1 choices **4**. Examples MD-VAL-0005, MD-VAL-0027, MD-VAL-0058, MD-VAL-0094.
- Jev routine cases elevated in raw choices **0**.
- Jev incorrect accepted recommendations **0**.
- GPT-4o-mini false p1 choices **4**. Examples MD-VAL-0005, MD-VAL-0027, MD-VAL-0058, MD-VAL-0094.
- GPT-4o-mini routine cases elevated in raw choices **63**. Examples MD-VAL-0002, MD-VAL-0007, MD-VAL-0011, MD-VAL-0013, MD-VAL-0014.
- GPT-4o-mini incorrect accepted recommendations **41**. Examples MD-VAL-0002, MD-VAL-0005, MD-VAL-0007, MD-VAL-0011, MD-VAL-0014.

### Remaining error patterns

| Model | Reference criterion | Raw choice | Cases |
| --- | --- | --- | ---: |
| Jev | T2 | P3_ROUTINE | 8 |
| Jev | T3 | P1_URGENT | 4 |
| Jev | T3 | P3_ROUTINE | 3 |
| Jev | T4 | P3_ROUTINE | 14 |
| GPT-4o-mini | R1 | P2_PRIORITY | 63 |
| GPT-4o-mini | T3 | P1_URGENT | 4 |

The shared false P1 choices were four T3 transfer-refill cases. The scheduled refill dates fell 12–15 days after assessment. MD-VAL-0005 is 13 days away, though the LLM rationale describes it as within seven days. MD-VAL-0027 instead treats the already reported administrative block as an immediate interruption of the later refill. The synthetic reference uses the documented service date.

The LLM elevated 63 of 67 routine cases to P2. For example, MD-VAL-0002 credits the correct 36-day interval to the open renewal response and then calls it within 30 days. Jev classified 25 T2/T3/T4 references as routine, including 14 pending required record corrections. The final safety check addresses operative urgent deadlines and made no overrides in this evaluation.


[Full disagreements and case-level evidence](disagreements.csv) · [Machine-readable metrics](metrics.json)
