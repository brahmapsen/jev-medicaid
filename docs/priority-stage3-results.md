# Stage 3 completion report

**Update:** the user subsequently approved the paid run, which completed successfully. See [live results](priority-stage3-live-results.md). The implementation/pre-approval record below is historical; root evaluation outputs now contain live results and the original mock report is archived in `evaluation/mock-validation/`.

Implementation and local validation are complete. **The full paid held-out comparison is not executed; cost approval is pending.** The root evaluation artifacts demonstrate the pipeline with conspicuously marked mock fixtures. Actual development smoke results are separate.

## Implemented and files

- `benchmark/data.py`: validates all 200 cases; checks exact/near duplicates, references and prior exposure; creates frozen group-stratified splits and contamination disclosures.
- `app/services/llm_priority_classifier.py`: general-purpose OpenAI/LangChain baseline using existing credentials/model and the same rubric/input boundary, structured outputs, deterministic settings where supported, sanitized failures, token usage and client latency. Confidence is self-reported, not calibrated probabilities.
- `benchmark/metrics.py`: all requested agreement, per-class, confusion, urgent-error, review/abstention, coverage, accepted-accuracy, latency and cost calculations with explicit denominators.
- `benchmark/report.py`: metrics JSON, watermarked confusion-matrix PNG, error CSV and complete benchmark report.
- `benchmark/execution.py`: reproducible model/prompt/code-bound quotation and explicit paid-run approval gate.
- `scripts/prepare_priority_evaluation.py`, `scripts/evaluate_priority.py`: offline preparation/estimation/mock report, small paired development smoke and approval-controlled live evaluation.
- `tests/test_priority_evaluation.py`: 24 mocked/preflight/metric tests.
- `evaluation/`: requested outputs, source audit, splits, cost quote, instructions and mock predictions. `evaluation/live-smoke/` contains real paired smoke responses and their original preparation/quote.
- `evaluation/README.md`: configuration, metric definitions, limitations, commands and approval procedure.

Updated `README.md`, `.env.example`, `pyproject.toml` and `uv.lock`. Matplotlib was added as a development dependency for plots. No Stage 1 dataset/policy/rubric, Stage 2 Jev classifier, FastAPI routing, database, RiskSignal or frontend changes were made. Nothing was published.

## Data findings

- 200 unique IDs/narratives and valid provisional labels; 0 exact duplicate pairs or contradictory identical-text reference pairs.
- 120 lexical near-duplicate pairs, including 18 whose masked numbers/dates can explain a different provisional label. No automatic label correction or independent validation is claimed.
- 14 connected groups combine scenario families, common generator branches and near-duplicate edges. No group or detected near pair crosses the split.
- Development: 160 cases (36 P1, 78 P2, 46 P3). Exploratory test: 40 (10 P1, 20 P2, 10 P3).
- Known Stage 2 live-exposed groups are development-only. However, prior generator/rubric development and manual case inspection create possible contamination. Some known manually inspected cases are in this retrospective test split. The held-out scenarios cover only reconsideration, extensions, threshold boundaries and variable income. A fresh, expert-reviewed holdout with unseen templates is recommended before strong model claims.

## Tests and execution

- **142 tests passed, 47 skipped** in the final regression suite; database-dependent tests skipped without `TEST_DATABASE_URL`.
- New tests cover hand-calculated metrics, API failures/refusals, confidence handling, token/cost availability, reproducible group splits, common input allowlisting, mock report generation and valid/invalid/stale cost approval.
- Dataset/rubric/Jev hashes and current quote consistency rechecked successfully.
- **Two cases per provider** were run live, exclusively on already-exposed development IDs MD-SYN-0001 and MD-SYN-0002. All four provider calls succeeded. Returned models: `jev-1.14.0` and `gpt-4o-mini-2024-07-18`. All four required review at their experimental thresholds. This is a connectivity demonstration, not a held-out result or confidence calibration.
- Estimated combined smoke cost from reported tokens and quoted public rates: $0.000935814. Actual billed cost is unknown.
- Root `evaluation/metrics.json`, `confusion_matrix.png`, `errors.csv`, and `benchmark_report.md` are **mock-only pipeline validation**, not provider performance. Fake timings/usage/decisions are explicitly marked.

## Cost awaiting approval

Current proposed full run: **40 paired test cases, 80 requests**.

- Planning estimate: **$0.032165292**.
- Conservative planning allowance: **$0.165343752**; suggested approved budget **$0.20**.
- Quote hash: `9cb650069a2e46443d9c29bcda8a87656df41e08c71f808d77237caa934e3049`.
- Account terms/Eventum credits and billed charges are unverified. The allowance is not a provider-enforced spending guarantee. Quote assumptions and official price sources are in `evaluation/cost_estimate.json`.

The user's execution controls require approval of estimated cost before full paid inference. No complete paid benchmark has been executed. A different model/prompt/source/split/threshold requires a new quote and approval.

## Run and review

```bash
cd /home/bsen/hlth/cipprojs/cvrg
uv sync --locked --group dev
.venv/bin/python -m pytest tests/test_priority_evaluation.py -q
```

See `evaluation/README.md` for offline reproduction and the gated live command. Use a fresh output directory so existing results and approval artifacts remain intact.

No conclusions about which model is better can be drawn from the mock report or the two-case smoke. Synthetic-label agreement, even after the approved run, must remain distinct from real-world clinical, operational or eligibility accuracy.

**Stop after Stage 3 and review the artifacts/cost before further paid execution.**
