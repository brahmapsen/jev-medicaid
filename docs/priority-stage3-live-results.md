# Approved Stage 3 live comparison

The user approved both models on the frozen 40-case exploratory held-out split, with a combined $0.20 planning budget. **80 requests completed: 40 Jev and 40 OpenAI, with zero API errors or missing predictions.** Models returned `jev-1.14.0` and `gpt-4o-mini-2024-07-18`.

| Measure | Jev | LLM |
| --- | ---: | ---: |
| Raw agreement with provisional references | 39/40 (97.5%) | 30/40 (75%) |
| Macro F1 | 0.9756 | 0.6000 |
| P1→P3 | 0/10 | 0/10 |
| P1→P2 | 0/10 | 0/10 |
| Human review | 40/40 | 40/40 |
| Primary abstention | 20/40 | 30/40 |
| High-confidence coverage | 50% | 25% |
| Automatically accepted routes | 0 | 0 |
| Accepted-route accuracy | Undefined | Undefined |
| Median client latency | 194 ms | 1,010 ms |
| p95 client latency | 446 ms | 1,619 ms |
| Estimated total cost | $0.006858012 | $0.012362700 |
| Estimated cost / 1,000 cases | $0.17145 | $0.30907 |

Combined estimated cost: **$0.019220712**. It uses reported tokens and the approved public-rate quote; actual billed cost remains unknown. No extra requests were made to adjust results.

The LLM's ten disagreements were all P3→P2 in confirmed-extension cases. Jev's one disagreement was P2→P1 in a boundary-income case. These scenario associations do not prove the models' internal reasoning. Both predicted a rubric special-review requirement on every case, so even high-confidence choices were not accepted automatically. Confidence values remain uncalibrated and are not comparable between models.

The 40 cases cover only four template families and include previously manually inspected examples. References are synthetic and not independently adjudicated. The ten P1 cases all concern reconsideration. These results therefore do not establish real-world clinical, operational or eligibility accuracy, autonomous-routing readiness or general performance across Medicaid cases.

The existing classifier, prompts, thresholds, dataset and split were not changed after results. Root `evaluation/` now contains copies of the actual required outputs. Original live artifacts are in `evaluation/approved-live-run/`; prior mock artifacts are in `evaluation/mock-validation/`; development smoke remains in `evaluation/live-smoke/`.

Verification checked all 40 selected IDs for both models, zero error statuses, the frozen quote/code/rubric/dataset fingerprints, and the computed metrics. No frontend, database, publishing or deployment changes were made. No repeat paid benchmark was run.
