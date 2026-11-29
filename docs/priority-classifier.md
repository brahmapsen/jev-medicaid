# Jev Caseworker Priority Classifier — benchmark Stage 2

The standalone classifier uses the official `typesafe-sdk` already installed in this repository. It leaves the FastAPI application, existing document/follow-up classifier, deterministic demo priorities and database unchanged. No LLM baseline or evaluation metrics are implemented.

## Official API contract

Verified November 15, 2026 against official [Python SDK docs](https://docs.typesafe.ai/sdk/python), [usage guide](https://docs.typesafe.ai/sdk/python/usage/basic), [model reference](https://docs.typesafe.ai/models) and the installed SDK **0.7.5**:

- `TypeSafeClient(...).system_one(state=..., questions=...)` with `Choice` questions.
- The SDK owns the official endpoint and bearer authentication; this implementation adds no custom endpoint or proxy.
- Model defaults to the documented version **`jev-1.14.0`**, pinned for reproducibility. The returned model ID is saved independently of the requested model.
- Choice supplies a selected label, class probabilities and confidence. Usage supplies input/output token counts when available.
- Billed dollar cost is not a field in this installed response contract. `api_cost_usd` stays null. Optional rate-based `estimated_cost_usd` is explicitly an estimate, not an Eventum invoice or credit balance. The official public model page lists $0.042/M input tokens and free output tokens, but the account's actual terms have not been verified.

The configured key works with the native TypeSafe API. Its issuer/account ownership cannot be established from the credential itself. If Eventum supplied a different gateway credential, its official host/authentication contract must be confirmed rather than inventing a proxy URL.

## Configuration

Set private environment variables or the existing backend-root `.env`. Do not commit keys or paste them into commands/chat:

| Variable | Default / meaning |
| --- | --- |
| `EVENTUM_JEV_API_KEY` | Eventum-supplied native API key; takes precedence when set |
| `TYPESAFE_API_KEY` | Existing key fallback if the Eventum-specific variable is absent |
| `PRIORITY_JEV_MODEL` | `jev-1.14.0` |
| `PRIORITY_JEV_CONFIDENCE_THRESHOLD` | `0.85`, an **experimental, unvalidated** confidence threshold |
| `PRIORITY_JEV_TIMEOUT_SECONDS` | `20`, bounded to 1–60 seconds (strictly greater than zero) |
| `PRIORITY_JEV_INPUT_USD_PER_MILLION` | Unset; optionally provide an account-verified price to record an estimate |

Explicit process variables override matching `.env` values. Avoid defining both credential names: the Eventum alias has precedence even if its value is empty. No credential is copied into manifests, predictions or logs. `JEV_MODE` and the old `JEV_CONFIDENCE_THRESHOLD=0.8` belong to the existing demo integration and do not control this standalone classifier. There are no live calls without explicit runner `--live`.

## Instructions and input boundary

The classifier extracts the definitions, decision table, human-review criteria and safeguards from [rubric.md](../rubric.md), stopping **before the 15 labeled examples**. Both typed questions receive those same trusted definitions. It does not invent new P1/P2/P3 definitions or use labels from the dataset. Rubric and instruction hashes are recorded, and the exact instruction text is saved per run.

Only `narrative` and an explicit `assessment_date` enter provider state. Case IDs stay local as join keys. The batch loader accepts exactly `case_id` and `narrative`, rejects extra annotation fields/known annotation markers, and never opens `cases.jsonl`, `annotations.jsonl` or reviewer sheets. Narratives are treated as untrusted evidence rather than instructions. This is a prompt-injection precaution, not a validated defense.

One request asks two questions: the three-class priority and a separate `review_required`/`no_special_review` choice derived from the rubric's special-review criteria. The latter is a model judgment, not an independent expert review. Any priority, including a high-confidence P1, can require review.

## Prediction contract and abstention

See [JSON Schema](priority_prediction.schema.json) and [Pydantic contract](../app/schemas/priority_prediction.py).

- `predicted_priority` preserves the raw valid model choice even when the application abstains.
- `status=abstained` / `abstained=true` when primary confidence is **below** the configured threshold or top priority probabilities tie. Confidence exactly 0.85 passes a default 0.85 check. No fourth priority class is introduced.
- `accepted_priority` is populated only when neither abstention nor any review reason applies. It is a candidate administrative route, never an eligibility or medical decision.
- `human_review_required=true` for primary abstention, a predicted rubric special-review condition, uncertain review-question confidence, or any error.
- `confidence` is provider-reported confidence; it is not substituted with maximum class probability or treated as measured accuracy. The same experimental confidence threshold conservatively guards the separate review choice.
- Results retain probabilities, review-question output, end-to-end client latency, token usage, cost availability/estimate, model IDs, input hash, timestamps and instruction provenance.
- API failures produce `status=error`, null predictions, abstention and a sanitized error code. Missing credentials, authentication, rate limits, connection failures, timeouts, missing fields, invalid distributions and malformed responses fail explicitly. There is no heuristic fallback or fabricated prediction.

Automatic SDK retries are disabled. SDK timeout bounds HTTP operations; it is not a hard kill of the entire process. Failed calls may still be billable even when usage is unavailable. The runner stops early on authentication/rate-limit errors and records selected versus attempted IDs/counts. Other failed cases are saved as error rows. An interrupted run keeps flushed completed rows; resume/retry automation is not included.

## Run

From the backend root:

```bash
cd /home/bsen/hlth/cipprojs/cvrg
# Prepare a three-case run without contacting Jev; output must not already exist.
.venv/bin/python -m scripts.run_priority_batch \
  --output /tmp/cvrg-priority-dry-run

# Explicit live smoke test: only the first three narratives, no labels loaded.
.venv/bin/python -m scripts.run_priority_batch --limit 3 --live \
  --output /tmp/cvrg-priority-live-smoke

.venv/bin/python -m pytest tests/test_priority_classifier.py tests/test_jev.py -q
```

Use a new output path for each run. Inputs default to `datasets/maryland_magi_adults/v0.1.0/narratives.jsonl` and assessment date **2026-11-15**, matching the snapshot, rather than today's wall-clock date. `--input`, `--assessment-date` and `--limit` are explicit overrides. Confirm that a changed date matches the narrative; the tool does not rewrite case facts.

Live outputs are `predictions.jsonl`, `run_manifest.json`, `run_summary.json`, `instructions.txt` and `prediction.schema.json`, separate from provisional labels and the immutable release. Dry runs write preparation artifacts only, never predictions. Outputs inside the dataset/input directory and existing output directories are rejected.

The runner supports up to 200 records. **A live limit greater than three is blocked unless `--approve-large-batch` is also supplied. Do not use that flag until the user explicitly approves the larger run. The full 200-case batch has not been run.** No accuracy, F1, agreement, calibration or other predictive evaluation is calculated.

## Live smoke evidence

Exactly three narratives were submitted, with no annotation join or label comparison. All responses named `jev-1.14.0` and passed contract validation:

| Case | Predicted priority | Provider confidence | Routing | Input/output tokens |
| --- | --- | ---: | --- | ---: |
| MD-SYN-0001 | P2_PRIORITY | 0.02 | Abstain; human review | 3996 / 82 |
| MD-SYN-0002 | P1_URGENT | 0.13 | Abstain; human review | 4021 / 84 |
| MD-SYN-0003 | P2_PRIORITY | 0.64 | Abstain; human review | 4113 / 82 |

Per-request client latency and full class distributions are in the saved prediction rows. Billed cost and rate-based estimates are null because billed cost is absent and no account price was configured. The 0.85 threshold was not adjusted after these observations. This verifies connectivity and abstention behavior only; no accuracy or label-agreement measurement was made.

## Verification and open questions

Mocked tests use the actual SDK with an in-memory HTTP transport, including request allowlisting, probability validation, threshold boundaries, special review, API errors, sanitized output and the large-batch gate. No unit test needs a real key or makes a network call.

The small live smoke test is a connectivity/contract demonstration, not a validated benchmark result. Its output is kept separately under `predictions/priority-stage2-live-smoke-2026-11-15/`.

Unresolved: Eventum-specific billing/credits and whether that account exposes more detailed cost metadata; empirical suitability of 0.85; calibration and reliability of the review choice; effects of asking the two questions together; robustness to realistic narratives and prompt injection; all policy uncertainties retained from Stage 1. These require later approved work, not invented API fields or Stage 3 metrics here.
