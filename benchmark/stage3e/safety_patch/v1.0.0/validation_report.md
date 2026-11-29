# Stage 3E-C safety patch regression results

Only task and deadline extraction changed. Both models used the frozen Stage 3B policy context, prompts, thresholds, urgency check and review routing. This is a regression on the same Stage 3D cases. Synthetic references were assigned from structured facts by Python under rubric v0.2.0. The cases are balanced by design and have no independent human validation. The experiment evaluates agreement with those synthetic references.

| Metric | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Completed | 200/200 | 200/200 |
| Raw P1 recall | 67/67 (100.0%) | 67/67 (100.0%) |
| Raw P1 precision | 94.4% | 94.4% |
| Raw agreement | 89.0% | 68.0% |
| Raw macro F1 | 0.885 | 0.607 |
| Final agreement | 89.0% | 68.0% |
| Final P1 recall | 100.0% | 100.0% |
| Overrides | 0 | 0 |
| Human review | 78/200 (39.0%) | 67/200 (33.5%) |
| Accepted coverage | 122/200 (61.0%) | 133/200 (66.5%) |
| Accepted agreement | 95.9% | 78.2% |
| Incorrect accepted | 5 | 29 |
| Median / p95 latency | 245 / 364 ms | 1811 / 2458 ms |
| Estimated API cost | $0.07402 | $0.11963 |

Wall time 127.9 seconds. Shared preprocessing 115.5 ms. Costs use the public rates inherited from Stage 3B and the recorded usage.

![Confusion matrices](confusion_matrices.png)

## jev-1.14.0

Raw P1→P2 **0** and P1→P3 **0**. Raw P2→P3 **17**. Of 0 overrides, 0 disagreed with the synthetic reference. All three cases were correctly classified in **44/66** contrast groups.

Errors **0**, retries **0**, unattempted **0**. Input/output tokens **1,762,496 / 46,933**.

| Reference | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 94.4% | 100.0% | 97.1% |
| P2_PRIORITY | 97.8% | 68.2% | 80.4% |
| P3_ROUTINE | 79.5% | 98.5% | 88.0% |

Stage 3C raw P1 recall **100.0%**, overall agreement **85.5%**, macro F1 **0.844** and review **45.5%**.

## gpt-4o-mini-2024-07-18

Raw P1→P2 **0** and P1→P3 **0**. Raw P2→P3 **0**. Of 0 overrides, 0 disagreed with the synthetic reference. All three cases were correctly classified in **7/66** contrast groups.

Errors **0**, retries **0**, unattempted **0**. Input/output tokens **718,228 / 19,822**.

| Reference | Raw precision | Raw recall | Raw F1 |
| --- | ---: | ---: | ---: |
| P1_URGENT | 94.4% | 100.0% | 97.1% |
| P2_PRIORITY | 50.8% | 93.9% | 66.0% |
| P3_ROUTINE | 100.0% | 10.4% | 18.9% |

Stage 3C raw P1 recall **100.0%**, overall agreement **66.5%**, macro F1 **0.578** and review **26.0%**.

## Wording and extraction

| Wording | Cases | Tasks extracted | Dates extracted | Jev correct | LLM correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| action_date | 67 | 67 | 64 | 61 | 50 |
| agency | 66 | 66 | 63 | 59 | 42 |
| by_date | 67 | 67 | 64 | 58 | 44 |

Wording was balanced within the matched priority groups. Families and case mixes can differ across wording buckets. This is an extraction sensitivity breakdown. Stage 3C is a separate case set and is included for context only. Matched synthetic variants are dependent observations.

[Metrics](metrics.json) · [Disagreements](disagreements.csv) · [Deadline regression rows](deadline_regression.csv)


## Same-case comparison with Stage 3D

| Model | Metric | Stage 3D | Stage 3E-C |
| --- | --- | ---: | ---: |
| jev | Raw P1 recall | 65.7% | 100.0% |
| jev | Raw P1 precision | 88.0% | 94.4% |
| jev | Raw overall agreement | 73.0% | 89.0% |
| jev | Raw macro F1 | 0.731 | 0.885 |
| jev | Final P1 recall | 65.7% | 100.0% |
| jev | Final P1 precision | 88.0% | 94.4% |
| jev | Final agreement | 73.0% | 89.0% |
| jev | Overrides | 0 | 0 |
| jev | Review rate | 85.5% | 39.0% |
| jev | Accepted agreement | 96.6% | 95.9% |
| jev | Median latency | 253 ms | 245 ms |
| jev | Estimated API cost | $0.07237 | $0.07402 |
| llm | Raw P1 recall | 85.1% | 100.0% |
| llm | Raw P1 precision | 78.1% | 94.4% |
| llm | Raw overall agreement | 57.5% | 68.0% |
| llm | Raw macro F1 | 0.486 | 0.607 |
| llm | Final P1 recall | 85.1% | 100.0% |
| llm | Final P1 precision | 78.1% | 94.4% |
| llm | Final agreement | 57.5% | 68.0% |
| llm | Overrides | 0 | 0 |
| llm | Review rate | 63.0% | 33.5% |
| llm | Accepted agreement | 60.8% | 78.2% |
| llm | Median latency | 2035 ms | 1811 ms |
| llm | Estimated API cost | $0.11594 | $0.11963 |

Raw same-case changes are paired descriptively. The providers may vary between runs even with fixed settings. These results also reuse the development cases used to validate extraction.

- jev changed 43 raw choices from wrong to correct and 11 from correct to wrong.
- llm changed 23 raw choices from wrong to correct and 2 from correct to wrong.

## Offline safety gate

Correct deadline **191/191**. Deadline precision **191/191**. Extension linkage **20/20**. Correct urgency override eligibility **200/200**. 4 cases remained unresolved.

The exact Stage 3E-B appointment extension no longer supplies a deadline or override. The valid processing counterpart still supplies the documented urgent date. The full suite passed before this freeze and both providers started from new checkpoints.

[Offline extraction metrics](extraction_metrics.json) · [Deadline regression rows](deadline_regression.csv)
