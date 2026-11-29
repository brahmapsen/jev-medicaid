# Stage 2 benchmark methodology

## Dataset and model inputs

The evaluation used the 300 Stage 1E v1.0.0 cases with 100 references in each priority class. Stage 1E manifest SHA-256 was `6ed7c57e1efe22e79e291cdf32f12bc5d63c31290afbab271c3969c1d018668c`. The [Stage 1E manifest](../../stage1e/v1.0.0/manifest.json) provides the per-file hashes and the [frozen catalog](../../stage1e/v1.0.0/frozen/maryland_magi_rules.json) provides rule references, dates and limitations. The input hashes and exact request configuration are in the [request manifest](request_manifest.json).

Both models received identical case narrative, assessment date and policy-rule findings, with rubric v0.2.0 in the instructions. Policy applicability was selected with the existing Stage 1D checks. The payload included rule IDs, versions, applicability status, effective dates and sources. Catalog summaries and limitations were included when supported in scope or unresolved in the contemporaneous snapshot. Case-specific clock findings, trigger dates from hidden facts, reference annotations and precomputed priorities were excluded. Unresolved Maryland work enforcement remained unresolved.

## Providers and execution

The frozen Arm B provider settings and 0.85 routing threshold were retained. This run adapts Arm B by excluding structured case clock findings and including scoped catalog summaries. It also requests a brief rationale as authorized for Stage 2. GPT-4o-mini returns one short evidence-grounded sentence via a strict output schema. Jev’s SDK does not return free text for a Choice, so Jev independently selects a brief rationale category in the same request. Its rationale choice does not change its priority or routing. See the [exact prompts and schemas](request_manifest.json).

The first evaluated case doubled as the connectivity check. Per-provider concurrency was capped at three. The runner allowed up to two retries on 429 and 503 responses, waiting 2 and 4 seconds. Checkpointed rows are skipped on resume. An interrupted in-flight request may have reached its provider before the client persisted a response. API status failures and available token usage are retained in the raw local checkpoints.

Confidence coverage counts raw valid choices at or above 0.85 over all cases. Jev also abstains for tied priority probabilities and refers low-confidence or affirmative special-review decisions. The LLM’s confidence is self-reported and uncalibrated. Its affirmative special-review decisions also prevent acceptance. Errors and successful abstentions are reported separately. Raw choices are scored even when the model abstains or routes to review. Missing choices reduce overall agreement and recall. Latency includes failed attempts and retry waits in each case. Agreement among accepted decisions uses only accepted decisions. Cost is estimated for usage returned by the providers, at [TypeSafe public rates](https://docs.typesafe.ai/models) and [OpenAI public rates](https://developers.openai.com/api/docs/models/gpt-4o-mini), with no cache discount.

## Reproduce locally

From the CoverageSignal project root, verify the dataset offline with `python -m scripts.generate_stage1e_benchmark --verify benchmark/stage1e/v1.0.0`. The live runner is `python -m scripts.run_stage2_benchmark`. It uses configured provider credentials and resumes the existing checkpoints when the request manifest matches. A fresh output directory would make new paid calls.

Reference priorities were generated programmatically using a deterministic P1/P2/P3 rubric applied to structured synthetic case facts. Reported classification metrics measure agreement with these reference labels, not agreement with independently assigned human labels.

The dataset is synthetic and artificially balanced. Its reference labels remain pending independent human validation. Real-world Medicaid eligibility accuracy and unresolved policy questions are outside the validated scope.
