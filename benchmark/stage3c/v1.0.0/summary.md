# Stage 3C validation summary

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
