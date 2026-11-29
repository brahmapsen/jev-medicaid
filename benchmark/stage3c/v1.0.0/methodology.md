# Stage 3C methodology

Reference priorities were assigned programmatically using a deterministic P1/P2/P3 rubric applied to structured synthetic case facts. These validation results measure agreement with synthetic reference labels, not agreement with independently assigned human labels or real-world Medicaid eligibility accuracy.

The 200-case dataset is approximately balanced by design (67 P1, 66 P2 and 67 P3) and does not represent real Medicaid caseworker queues. It uses 16 new scenario families. Cases share templates, so nominal case-level intervals and McNemar tests do not adjust for within-family dependence. The 2026-11-15 assessment date limits policy claims to the frozen Maryland catalog observation. Work-reporting applicability remains gated. See [dataset checks](dataset_validation.md) and the [Stage 1E policy catalog](../../stage1e/v1.0.0/frozen/maryland_magi_rules.json).

## Model inputs and frozen pipeline

Both providers received the same narrative, assessment date, narrative-derived evidence and effective-dated policy context. The [execution input snapshot](execution_inputs.json) records exact prompts, configurations, full pre-wrapper evidence and hashes. The [Stage 3B freeze](../../stage3b/v1.0.0/frozen_manifest.json) pins the rubric v0.2.0, provider models, code and prompts. The Stage 3B request model names were reused without alteration, including the GPT-4o-mini alias. Every returned identifier was checked against the exact model observed in Stage 3B. Expected and requested IDs, generation and freeze timestamps, seed and hashes are in the [validation manifest](manifest.json).

The Stage 3B model request, reply parser, deadline check and review routing were called without changes. Provider inputs excluded hidden structured case facts, reference priorities, rubric criterion annotations, reference rationales and scenario IDs. An unchanged safety rule may raise a raw P2 or P3 response to P1 when the evidence supports an operative urgent deadline. Overrides require human review. Raw model choices, final recommendations and accepted recommendations are evaluated separately.

## Execution and analysis

The first evaluated row was reused as the connectivity check. Calls were checkpointed per provider with three workers, up to two retries for HTTP 429 or 503, and waits of two and four seconds. Raw latency excludes shared extraction and policy lookup. It includes retry waits. Cost estimates reuse the Stage 3B public rate assumptions and available provider usage. No billed total was available.

P1 recall denominators include all 67 P1 reference cases. Overall agreement includes all 200 cases. Missing predictions reduce recall and agreement. Per-class precision uses the predicted class denominator, and accepted agreement uses accepted recommendations only. Paired comparisons use Jev-only and LLM-only correctness against the synthetic reference on the same cases. Raw and final agreement and P1 recall use 95% Wilson intervals. The report compares with Stage 3B as a development baseline. Cohort differences preclude a causal interpretation of any performance change.

## Reproduction

Run from the CoverageSignal project root. The offline integrity command is `python -m scripts.run_stage3c --freeze-only`. For an existing release it validates the stored file and prior hashes. For a fresh directory it would generate and freeze the dataset. To regenerate the reports without any model calls, use:

```python
from benchmark.stage3c_report import report
from scripts.run_stage3c import OUT, prepare

_, _, _, _, cases, manifest = prepare()
report(OUT, cases, manifest)
```

Provider checkpoints retain responses and raw and final decisions. The live runner skips previously checkpointed provider/case pairs for matching evidence. Running with missing checkpoints initiates paid requests.
