# Benchmark architecture

This is a standalone Python research repository. Read [Status](STATUS.md) for outcomes, [Plans](PLANS.md) for dataset lineage and [Decisions](DECISIONS.md) for design rationale. The diagrams describe recorded experiments. The final held-out run stopped before classification.

## Components and generations

The [package metadata](pyproject.toml) retains the name `coveragesignal-api`. Commit `1e7be32` removed the application server and database infrastructure. No server or database is required.

| Layer | Responsibility and source |
| --- | --- |
| Settings and types | [Settings](app/core/config.py), [classification schemas](app/schemas/classification.py) and [priority contracts](app/schemas/priority_prediction.py) define the early adapters' configuration and typed inputs and outputs. |
| Original adapters | [Jev priority](app/services/priority_classifier.py) and [LLM baseline](app/services/llm_priority_classifier.py) serve the [exploratory evaluator](scripts/evaluate_priority.py). [Jev document classification](app/services/jev_classifier.py) belongs to the separate [historical evaluation](docs/stage-4-results.md). |
| Original evaluation | [Data](benchmark/data.py) prepares and verifies the split. [Execution](benchmark/execution.py) handles estimates and approval. [Metrics](benchmark/metrics.py) and [reporting](benchmark/report.py) produce local outputs. |
| Research releases | [Benchmark](benchmark/) holds versioned data, configurations, response records, metrics and reports alongside stage-specific Python modules. [Scripts](scripts/) contains orchestration, generation, reviewer tools and audits. |
| Later provider calls | [Stage 2 runner](scripts/run_stage2_benchmark.py) and [3B runner](scripts/run_stage3b.py) implement benchmark-specific requests. Inspect these when tracing later predictions instead of assuming the early adapters define every run. |

## Case generation and reference labels

```mermaid
flowchart TD
    A[Synthetic scenario] --> B[Structured facts]
    B --> C[Policy and rubric checks]
    C --> D[Provisional reference]
    B --> E[Narrative and assessment date]
    E --> F[Classification pipeline]
    F --> G[Local scoring by case ID]
    D --> G
```

The diagram shows the separation of reference labels from inference. The exact inputs vary by generation.

- The [original generator](scripts/generate_maryland_dataset.py) and [validator](scripts/validate_maryland_dataset.py) belong to the [original release](datasets/maryland_magi_adults/README.md). Its [policy materials](policy/) and [rubric](rubric.md) predate the later freeze.
- [Stage 1D scenarios](benchmark/stage1d/scenarios.py), [policy and clock checks](benchmark/stage1d/policy.py) and [priority construction](scripts/generate_stage1d_development.py) support structured development cases. [1E scenarios](benchmark/stage1e/scenarios.py) and the [release generator](scripts/generate_stage1e_benchmark.py) produced the [frozen comparison corpus](benchmark/stage1e/v1.0.0/README.md).
- [3C case construction](benchmark/stage3c_cases.py) uses scenario families. The [3D generator](benchmark/stage3d/v1.0.0/generator.py) builds matched contrasts. [3G](benchmark/stage3g/v1.0.0/generator.py) used a separate generator and seed 2026120603. Its [validation report](benchmark/stage3g/v1.0.0/dataset_validation_report.md) covers overlap, label reproduction and payload checks.
- The [review interface](scripts/review_benchmark_app.py) and agreement tools for the [earlier holdout](scripts/reviewer_agreement.py) and [1E](scripts/stage1e_agreement.py) support independent review. Blank reviewer fields are not votes. Provisional labels and adjudication remain separate.

The [1E freeze](benchmark/stage1e/v1.0.0/manifest.json) describes candidate arms. [Stage 2](benchmark/stage2/v1.0.0/methodology.md) adapted Arm B with scoped policy findings and excluded hidden clock findings. [3A](benchmark/stage3a/v1.0.0/audit_report.md) checked objects before provider wrapping. It had no wire capture or provider echo.

## Narrative evidence and classification

```mermaid
flowchart TD
    A[Narrative and assessment date] --> B[Evidence extraction]
    C[Frozen policy catalog] --> B
    B --> D[Shared evidence]
    D --> E[Jev Choice questions]
    D --> F[GPT-4o-mini strict JSON]
    E --> G[Raw decision per provider]
    F --> G
    G --> H[Deadline override and review rules]
    B --> H
    H --> I[Final priority and review reasons]
    I --> J[Local evaluation]
    G --> J
```

### Inputs and provider contracts

The [3B pipeline](benchmark/stage3b_pipeline.py) constructs evidence from the narrative, assessment date and [frozen catalog](benchmark/stage1e/v1.0.0/frozen/maryland_magi_rules.json). It retains the narrative, extracted facts with evidence spans and uncertainty, and effective-dated policy findings. References, hidden facts, scenario tags and generator rationales stay outside the provider payload.

The [3B design](benchmark/stage3b/v1.0.0/pipeline_design.md) and [provider settings](benchmark/stage3b/v1.0.0/model_configurations/providers.json) document different output contracts.

- Jev answers separate priority, criterion and review questions. Its rationale uses the chosen criterion and available evidence. Missing information comes from extraction.
- GPT-4o-mini supplies a structured response including generated rationale and missing information.
- Requested and returned identifiers are distinct fields. The [3G protocol](benchmark/stage3g/v1.0.0/evaluation_protocol.md) specifies Jev `jev-1.14.0` and the GPT alias `gpt-4o-mini` with expected snapshot `gpt-4o-mini-2024-07-18`. These were expectations for 3G.

### Extraction versions and call paths

| Experiment | Implementation path |
| --- | --- |
| 3B, 3C, 3D | [3C](scripts/run_stage3c.py) and [3D](scripts/run_stage3d.py) import 3B evidence construction and reuse the [3B prediction path](scripts/run_stage3b.py). The [original retrospective](scripts/run_original_200.py) applies the frozen pipeline to older cases. |
| 3E-B | [Revised extractor](benchmark/stage3e_extractor.py) and [regression runner](scripts/run_stage3e.py). The [saved control](benchmark/stage3e/regression/v1.0.0/safety_stop.json) documents an appointment incorrectly linked to a signed application. |
| 3E-C | [Safety-patched extractor](benchmark/stage3e_safe_extractor.py) and [runner](scripts/run_stage3e_c.py) reuse 3B prediction and routing with the original 3D cases. [Case-level checks](benchmark/stage3e/safety_patch/v1.0.0/deadline_regression.csv) record date and extension handling. |
| 3G | [Frozen pipeline manifest](benchmark/stage3g/v1.0.0/frozen_pipeline_manifest.json) pins the 3E-C path. The release includes a generator and saved preflight evidence. There is no dedicated end-to-end 3G runner or test module in this snapshot. |

### Routing after a provider response

In [route](benchmark/stage3b_pipeline.py), the raw choice remains available as `predicted_priority`. A supported operative deadline at most seven calendar days away, including overdue dates, raises raw P2 or P3 to final P1. The router records U1 and the evidence and always refers overrides for review. A missing choice stays unclassified.

Review reasons include model referral, missing confidence or confidence below 0.85, a priority tie, ambiguous deadline linkage, a missing pending task, unknown or conflicting criterion and a missing prediction. The Jev review confidence does not independently gate acceptance. The router sets `accepted_priority` only when no review reason remains.

## Stage 3G preprocessing gate

```mermaid
flowchart TD
    A[Frozen 3E-C pipeline] --> C[Verify integrity]
    B[200 new synthetic cases] --> C
    C --> D[Compare extraction with structured references locally]
    D --> E[Deadline and override checks failed]
    E --> F[Stopped before inference]
    F --> G[Zero requests to either provider]
```

The [preflight](benchmark/stage3g/v1.0.0/phase_c_preflight.json) checked whether the extractor supplied sufficient evidence for the urgency safeguard. Eligibility for an override can be measured without a prediction. An actual override requires a raw choice. See [final status](STATUS.md#stage-3g-final-disposition) for denominators and thresholds.

## Scoring and recorded artifacts

For the original comparison, see [evaluation](evaluation/README.md) and [early predictions](predictions/). For later runs, start at the release report and inspect its adjacent metrics, prediction CSVs or raw JSONL records. Use the release's own scorer, including [Stage 2](benchmark/stage2_report.py), [3B](benchmark/stage3b_report.py), [3C](benchmark/stage3c_report.py), [3D](benchmark/stage3d_report.py), [3E](benchmark/stage3e_report.py) and the [retrospective](benchmark/original_200_report.py).

| Measure | Interpretation |
| --- | --- |
| Raw and final agreement | Compare the provider choice and the routed recommendation separately with the reference. Missing choices cannot count as matches. A reviewed prediction can still match. |
| P1 recall and precision | Divide correct P1 choices by reference P1 cases for recall and by predicted P1 cases for precision. Inspect P1→P2 and P1→P3 separately for severity. |
| Macro F1 | Average class F1 values equally. Check the release's zero-denominator convention. |
| Review, abstention and coverage | Review includes additional safeguards beyond confidence abstention. High-confidence coverage counts qualifying choices over the cohort. Accepted coverage counts recommendations that clear all routing rules. |
| Accepted agreement | Divide correct accepted choices by accepted choices. With none accepted the result is undefined. |
| Timing and usage | [3C methodology](benchmark/stage3c/v1.0.0/methodology.md) separates shared preprocessing from provider latency including retries. Estimated usage costs depend on recorded tokens and rates. |

Confidence is uncalibrated across providers. For a concrete audit, [3D Jev rows](benchmark/stage3d/v1.0.0/predictions_jev.csv) contain 146 raw matches among 200 cases. Filtering to the 67 P1 references yields 44 raw P1 matches. Compare with the [3D metrics](benchmark/stage3d/v1.0.0/metrics.json).

## Tests

| Existing suites | Coverage |
| --- | --- |
| [Jev](tests/test_jev.py), [priority classifier](tests/test_priority_classifier.py) | Historical classification, provider contracts and review behavior |
| [Maryland dataset](tests/test_maryland_dataset.py), [1D development](tests/test_stage1d_development.py) | Synthetic cases, policy checks and rubric scenarios |
| [Priority evaluation](tests/test_priority_evaluation.py) | Evaluation, metrics and execution safeguards |
| [Earlier holdout](tests/test_held_out_benchmark.py), [1E release](tests/test_stage1e_benchmark.py) | Reviewer agreement and historical snapshot assertions |
| [3B](tests/test_stage3b_pipeline.py), [3E extractor](tests/test_stage3e_extractor.py), [3E safety patch](tests/test_stage3e_safety_patch.py) | Extraction, routing, same-task extensions, negative controls and frozen 3D regression |

## Offline verification

For installed environments see [agent instructions](AGENTS.md#local-checks). The [README](README.md#setup-and-offline-analysis) covers dependency installation and the earlier mock evaluation. Installation may require network access. The mock exercises reporting only. Historical byte-for-byte release replay requires a separate checkout of `b9416b7`.

From the repository root, this standard-library check verifies the saved 3G files without importing benchmark code or regenerating data.

```sh
python3 -B - <<'PY'
import hashlib
import json
from pathlib import Path

release = Path("benchmark/stage3g/v1.0.0")
record = json.loads((release / "phase_c_preflight.json").read_text())
freeze = release / "frozen_pipeline_manifest.json"
files = json.loads(freeze.read_text())["sha256"]
if len(files) != record["freeze_hashes_verified"]:
    raise SystemExit("Unexpected frozen file count")
checks = {Path(name): digest for name, digest in files.items()}
checks[freeze] = record["pipeline_freeze_sha256"]
checks[release / "cases.jsonl"] = record["dataset_sha256"]
for path, digest in checks.items():
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"Hash mismatch in {path}")
print(f"Verified {len(files)} pipeline files, pipeline manifest and dataset")
PY
```

A match confirms file integrity relative to the saved record. It does not rerun the safety gate, validate the reference labels or establish provider availability.
