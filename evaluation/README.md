# Stage 3 — Jev vs. LLM evaluation

**The approved live comparison is complete: 40 paired held-out cases, 80 successful API requests.** Root `metrics.json`, `confusion_matrix.png`, `errors.csv` and `benchmark_report.md` now contain the actual run, also preserved in [approved-live-run](approved-live-run/). The earlier artificial fixture report is preserved in [mock-validation](mock-validation/); its timings, confidence and usage are fabricated fixtures.

The earlier small connectivity test is separate in [live-smoke](live-smoke/). It used the same two already-exposed development narratives for both providers: two Jev and two OpenAI requests. All four returned valid decisions. That is not a held-out comparison or evidence of generalization. All four requested human review at their unvalidated thresholds.

## Artifacts

| Path | Meaning |
| --- | --- |
| `data_audit.json` | Duplicate/near-duplicate analysis, label-consistency qualifications and prior exposure |
| `splits.json` | Frozen reproducible development/test IDs, template groups, distributions and source hashes |
| `cost_estimate.json` | Current proposed paid run, rates, assumptions and approval hash |
| `metrics.json` | Actual approved paired-run metrics |
| `confusion_matrix.png` | Actual paired-run chart; NO_PRED column retains API/missing failures |
| `errors.csv` | Actual disagreement cases with narratives, both predictions, confidence and reference annotations |
| `benchmark_report.md` | Dataset, limitations, methodology, demonstrated metrics, urgent-error analysis, latency/cost and recommendations |
| `jev_predictions.jsonl`, `llm_predictions.jsonl` | Actual provider predictions; no reference labels embedded |
| `execution_manifest.json` | Exact instructions, selected IDs, mode and quotation reference |
| `live-smoke/` | Actual two-case development smoke, its original quote and separate report/metrics |

All outputs remain local. No frontend changes, publication or deployment are included.

## Data and split method

The validated Stage 1 release has 200 unique IDs/narratives and valid provisional references: 46 P1, 98 P2, 56 P3. There are no exact duplicate pairs or contradictory labels for identical text. The audit found 120 near-duplicate pairs, including 18 with differing labels after masking dates/amounts. Those differences can be intentional priority-boundary examples, not automatically annotation mistakes. Generator-derived rubric consistency is checked by the existing validator; this is not independent label validation.

Group construction unions entire scenario families, families sharing a generator branch, and connected pairs with word-trigram Jaccard similarity >=0.94 on literal or number/date/amount-masked text. This creates 14 indivisible groups. The similarity screen is lexical and cannot prove all semantic near-duplicates were found. All narratives also share some boilerplate; that alone does not make distinct workflow scenarios the same task template.

Using fixed seed `20261115`, bounded exact subset search minimizes sample-size and per-class deviations from a 20% test target. Result:

| Split | P1 | P2 | P3 | Total |
| --- | ---: | ---: | ---: | ---: |
| Development | 36 | 78 | 46 | 160 |
| Exploratory test | 10 | 20 | 10 | 40 |

No grouped template or detected near-duplicate pair crosses the split. Known Stage 2 live-exposed groups are development-only. Exact class proportions are approximate because groups cannot be divided.

**Contamination warning:** no evidence was found of fine-tuning or Jev prompt optimization against all 200 reference labels. Nevertheless, the rubric and generator share a design history, implementation tests processed all cases, and selected cases were manually inspected before splitting. Some manually inspected cases are in this retrospective test set; IDs are disclosed in the audit. The test covers only reconsideration, extended deadlines, income boundaries and variable income. It does not establish performance on every workflow pattern. The recommendation is to generate a fresh, independently labeled holdout with unseen scenario templates after freezing both models' instructions.

## Models and allowed inputs

- Jev uses the **unchanged Stage 2 classifier** and `jev-1.14.0`; source/rubric fingerprints are verified before execution. No prompt or threshold improvement was made for benchmark scores.
- The new [LLM baseline](../app/services/llm_priority_classifier.py) uses existing `OPENAI_API_KEY`, `OPENAI_MODEL` and `AI_TIMEOUT_SECONDS`. Current configuration is `gpt-4o-mini`, returned as `gpt-4o-mini-2024-07-18` during smoke. The current official model page labels it deprecated; it still answered this smoke. There is no automatic fallback. Changing the model requires verifying pricing and preparing a new quote.
- Both receive only `narrative` and the fixed assessment date `2026-11-15`, with the same trusted rubric definitions, excluding the 15 labeled examples. Case IDs, references, policy annotations, provisional labels, rationales, scenario groups and split assignment never enter model state. Reference annotations are joined **after** inference for analysis only.
- The LLM uses LangChain/OpenAI strict structured output, `temperature=0`, a 256-output-token cap and zero automatic retries. Cloud responses are not guaranteed reproducible despite deterministic settings. LangSmith tracing is explicitly disabled for the baseline call.
- `BENCHMARK_LLM_CONFIDENCE_THRESHOLD` defaults to experimental 0.85; `BENCHMARK_LLM_MAX_OUTPUT_TOKENS` defaults to 256. Optional `BENCHMARK_LLM_INPUT_USD_PER_MILLION` / `BENCHMARK_LLM_OUTPUT_USD_PER_MILLION` populate classifier-level estimates. These do not replace the frozen benchmark quotation.

Jev confidence/probabilities are API-reported; they have not been calibrated on this task. LLM confidence is a **self-reported number**, not a probability distribution, API token probability or calibrated certainty. LLM `probabilities` stays null. Applying a nominal 0.85 threshold to both is an experimental routing demonstration; numeric confidence values and high-confidence coverage must not be treated as equivalent certainty. Special human review is independent of raw priority for both models.

## Metric definitions

Raw priority accuracy, macro F1, per-class precision/recall/F1, confusion matrix and urgent-case errors use all selected IDs. Valid raw predictions count even when abstained. Missing/API-error records remain in the denominator with NO_PREDICTION, rather than silently disappearing. P1→P3 percentage divides by the number of reference P1 cases; P1→P2 counts and accepted P1→P3 counts are separate.

Human-review rate and abstention rate are reported separately. High-confidence coverage means a valid raw choice with that model's confidence >= its configured threshold; this can still require special review. Accepted coverage/accuracy require no abstention or review and a non-null accepted route. No accepted cases gives null accepted accuracy, not zero. All three labels are included in macro F1; class zero-divisions yield zero by convention.

Latency is client elapsed time over attempted requests, including failed attempts; p95 uses linear interpolation. Estimated cost/1,000 attempted cases requires known reported input/output usage for every attempted row and recorded rates. Otherwise it remains null, with known usage coverage shown. Unattempted cases are not costed as free calls. Estimates do not establish billed charges, and errors can be billed even when their usage is unavailable.

Error categories are scenario-derived review tags, not proven causal explanations. Real recurring failure claims require paid held-out results and human examination. Neither synthetic-label agreement nor a two-case smoke demonstrates clinical, real-world operational or eligibility accuracy.

## Reproduce without paid calls

From the backend root:

```bash
uv sync --locked --group dev
.venv/bin/python -m pytest tests/test_priority_evaluation.py -q
# New output directory: preserve the shipped frozen preparation and any results.
.venv/bin/python -m scripts.prepare_priority_evaluation --output /tmp/cvrg-eval-prepared
.venv/bin/python -m scripts.evaluate_priority --mode estimate --prepared /tmp/cvrg-eval-prepared
.venv/bin/python -m scripts.evaluate_priority --mode mock \
  --prepared /tmp/cvrg-eval-prepared --output /tmp/cvrg-eval-mock
```

The dataset, rubric and Jev source must retain their recorded hashes. The split includes known exposure from local prediction manifests; adding exposure records before a new preparation can change the eligible groups. The baseline/provider smoke is explicit and limited to the first two known-exposed development IDs:

```bash
.venv/bin/python -m scripts.evaluate_priority --mode smoke \
  --prepared evaluation --output /tmp/cvrg-eval-new-live-smoke
```

This makes **four paid requests**, two per provider. It does not touch held-out cases. Use fresh output directories; prior predictions/reports are never overwritten. Preparation and mock execution make no provider calls. Plotting uses matplotlib, added as a development dependency.

## Paid benchmark approval — approved and executed

The current quotation is for **40 paired test cases / 80 requests**, not all 200 cases:

- Planning estimate: **$0.032165292**.
- Conservative planning allowance: **$0.165343752**; an approved **$0.20 budget** covers it.
- Official public rates checked November 15, 2026: Jev $0.042/M input tokens, free output; GPT-4o mini $0.15/M input and $0.60/M output. No cache discounts assumed. Eventum/account-specific billing terms remain unverified.
- Input planning uses UTF-8 bytes/4, with framing allowance; the conservative allowance treats each UTF-8 byte as a token, reserves maximum LLM output and adds 50%. This is a transparent planning allowance, **not a provider-enforced billing guarantee**.
- Live development smoke reported token usage gave an estimated combined cost of **$0.000935814** under those rates. Actual billed cost is unknown.

Read `cost_estimate.json` before approval. A paid run requires both the exact `approval_sha256` from that file and an explicit approved budget, with frozen source/prompt/model/threshold validation. A changed model, rubric, code, split or limit invalidates the quote. The user approved the $0.20 budget and this run completed. The following shows the gated command; do not repeat paid inference without a new instruction:

```bash
.venv/bin/python -m scripts.evaluate_priority --mode live \
  --prepared evaluation --output evaluation/approved-live-run \
  --approved-estimate-sha256 "COPY_APPROVED_HASH_FROM_COST_ESTIMATE" \
  --approved-budget-usd 0.20
```

The gate rejects absent/wrong hashes, changed frozen inputs and nonfinite/insufficient budgets before calls. A planning remaining-budget check runs per pair; unknown billing usage or account/rate-limit errors stop further requests. Already completed rows are flushed. This is not a hard provider spending cap. A stopped run still evaluates all selected IDs with missing predictions visible. Resume/automatic retries are not implemented; another run can repeat paid requests.

API references: [OpenAI GPT-4o mini](https://developers.openai.com/api/docs/models/gpt-4o-mini), [LangChain structured output](https://reference.langchain.com/python/langchain-openai/chat_models/base/BaseChatOpenAI/with_structured_output), [Jev models/pricing](https://docs.typesafe.ai/models).

**Stage 3 approved paid comparison completed.** No automatic publishing occurred. Further tuning, reruns or new paid inference require a new instruction.

## Completed checks

The final regression suite reported **142 passed, 47 skipped** (database-dependent tests were not configured). This includes **24 Stage 3 tests** for mocked baseline responses, input separation, hand-checked metrics, group/similarity leakage, output generation and cost-approval controls. The Stage 1 dataset and Stage 2 Jev source/rubric fingerprints remain intact. See [completion report](../docs/priority-stage3-results.md).


## Approved live results

The user approved the combined $0.20 budget. All 80 calls completed successfully. Raw agreement with provisional synthetic references: Jev **39/40 (97.5%)**, LLM **30/40 (75%)**. All 40 cases were routed to human review by both classifiers; no accepted-route accuracy can be computed. Estimated combined token cost **$0.019220712**, with actual billing unknown. Full limitations, per-class scores, confidence caveats, urgent-case analysis and timings are in [benchmark_report.md](benchmark_report.md).
