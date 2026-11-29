# Maryland benchmark Stage 2 — completion report

Stage 2 adds an isolated Jev priority classifier using official TypeSafe SDK 0.7.5 and documented `jev-1.14.0`. Existing FastAPI behavior and the Stage 1 release are preserved. No full-batch inference, LLM baseline or predictive evaluation was performed.

## Files

Created:

- `app/services/priority_classifier.py`: separate environment configuration, rubric-only instructions, official SDK calls, response checks, sanitized failures and review/abstention routing.
- `app/schemas/priority_prediction.py`: strict narrative input and typed prediction output with routing invariants.
- `scripts/run_priority_batch.py`: narrative-only batch runner, dry-run default, three-call safety gate, separate append-per-case output and protected dataset paths.
- `tests/test_priority_classifier.py`: 26 mocked tests using the actual SDK transport.
- `docs/priority-classifier.md`, `docs/priority_prediction.schema.json`, this report.
- `predictions/priority-stage2-live-smoke-2026-11-15/`: three live prediction rows plus run manifest, summary, exact instructions and the schema captured at execution time. The saved rows also validate against the final stricter schema.

Modified `README.md` and `.env.example` with setup and execution instructions. No private `.env`, runtime router, existing Jev classifier, database, policy catalog, rubric, synthetic dataset, RiskSignal or frontend files were changed.

## Verification

- **26 classifier unit tests passed.** Mocked SDK responses cover probability distributions, experimental threshold boundaries, rubric special review, missing keys, API errors/timeouts, sanitized failures, input boundaries, environment precedence, output routing invariants and the larger-batch gate.
- **59 focused tests passed**, combining the classifier, existing Jev integration and dataset tests.
- **118 passed, 47 skipped** in the final regression run. Database-dependent tests skipped because `TEST_DATABASE_URL` is unset; no full database regression verification is claimed. The first sandboxed broad run stalled in TestClient and was stopped; the completed regression runs used the approved environment outside that restriction.
- Stage 1 dataset hash/integrity validation passed unchanged.
- **Three live requests, three valid responses, zero API errors**, all from `jev-1.14.0`. Reported primary confidence values were 0.02, 0.13 and 0.64. All three abstained at the unchanged experimental 0.85 threshold and require human review. No comparison to provisional labels or predictive metrics was performed.
- Token usage and per-request client latency were captured. Billed cost was not returned; estimated cost remains null because no account rate was configured.

## Commands

```bash
cd /home/bsen/hlth/cipprojs/cvrg
.venv/bin/python -m pytest tests/test_priority_classifier.py -q
.venv/bin/python -m scripts.run_priority_batch --output /tmp/cvrg-priority-dry-run
# Explicit small live smoke, with private credentials configured and a fresh output path:
.venv/bin/python -m scripts.run_priority_batch --limit 3 --live \
  --output /tmp/cvrg-priority-live-smoke
```

See [configuration and API references](priority-classifier.md) before running. No command for the full 200-case live batch was executed. Requests over three are blocked unless the caller supplies the explicit large-batch approval flag after obtaining user approval.

## Remaining questions and stop boundary

The configured credential successfully authenticated with the native official API; its Eventum issuer/account provenance cannot be inferred from the secret. Eventum-specific credits, billing rates or richer billing endpoints were not verified. Billed cost is not represented in the installed SDK response; no endpoint/field was invented to fill that gap.

Confidence threshold 0.85 is experimental, not validated. The special-review choice and its confidence also need later validation. Asking two questions together, prompt sensitivity and robustness are unmeasured. Source-policy ambiguities and provisional synthetic labels remain unchanged. Errors can be billable despite missing usage; automatic retries/resumption are not implemented.

**Stop after Stage 2.** Further live batch inference requires approval. LLM baseline and evaluation metrics remain deferred to Stage 3.
