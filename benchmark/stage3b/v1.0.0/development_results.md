# Stage 3B development results

One candidate was fixed from the Stage 3A diagnosis before model calls. All cases were exposed in Stage 2. The split is an internal check and all metrics compare against provisional programmatic labels.

| Cohort | Model | Stage 2 P1 recall | Raw P1 recall | Final P1 recall | Raw agreement | Final agreement | Final review | Accepted coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all 300 (300) | jev | 28.0% | 59.0% | 59.0% | 73.7% | 73.7% | 81.3% | 18.7% |
| unflagged exploratory (203) | jev | 27.1% | 58.6% | 58.6% | 71.4% | 71.4% | 82.3% | 17.7% |
| development (204) | jev | 29.4% | 57.4% | 57.4% | 74.0% | 74.0% | 82.4% | 17.6% |
| internal check (96) | jev | 25.0% | 62.5% | 62.5% | 72.9% | 72.9% | 79.2% | 20.8% |
| all 300 (300) | llm | 53.0% | 86.0% | 86.0% | 59.3% | 59.3% | 71.7% | 28.3% |
| unflagged exploratory (203) | llm | 64.3% | 88.6% | 88.6% | 69.5% | 69.5% | 68.0% | 32.0% |
| development (204) | llm | 54.4% | 85.3% | 85.3% | 59.3% | 59.3% | 73.5% | 26.5% |
| internal check (96) | llm | 50.0% | 87.5% | 87.5% | 59.4% | 59.4% | 67.7% | 32.3% |

## All-case detail

**jev** raw P1 precision 88.1% with 41 P1-to-P2 and 0 P1-to-P3 errors. Raw macro F1 0.738. Final P1 precision 88.1% after 0 overrides, 0 differing from provisional references after override. Accepted agreement 100.0%. Median/p95 latency 267/362 ms. 2,799,731 input and 70,873 output tokens. Known-usage estimated cost $0.11759. 0 errors and 0 unattempted cases. Stage 2 median/p95 was 284/374 ms with estimated known-usage cost $0.09472.

**llm** raw P1 precision 89.6% with 14 P1-to-P2 and 0 P1-to-P3 errors. Raw macro F1 0.494. Final P1 precision 89.6% after 0 overrides, 0 differing from provisional references after override. Accepted agreement 78.8%. Median/p95 latency 1799/2456 ms. 1,204,463 input and 33,582 output tokens. Known-usage estimated cost $0.20082. 0 errors and 0 unattempted cases. Stage 2 median/p95 was 1273/1601 ms with estimated known-usage cost $0.13597.

Execution wall time 186.4 seconds. Extraction plus policy selection took 156.0 ms across 300 payloads. Public rate estimates are inherited from Stage 2.

[Per-class metrics and Stage 2 deltas](metrics.json) · [Confusion matrices](confusion_matrices.png) · [Routing counts](routing_analysis.md)
