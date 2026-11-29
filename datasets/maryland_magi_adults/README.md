# Synthetic Maryland MAGI adult benchmark — Stage 1C

## Review held-out cases in your browser

The local Streamlit viewer opens the read-only Stage 3B and Stage 3C results by default. Add `--blinded` after the standalone `--` to open the 90-case blinded [Stage 1E worksheet](../../benchmark/stage1e/v1.0.0/human_labeling.csv). Run from the CoverageSignal project root:

```sh
uv run --no-project --with streamlit==1.67.0 python -m streamlit run scripts/review_benchmark_app.py --server.address 127.0.0.1 --browser.gatherUsageStats false -- --reviewer a
```

Open http://127.0.0.1:8501. Read the case and assessment date, consult the sidebar review guide, then enter a priority, rationale and uncertainty flag. Click **Save and next**. If the evidence does not support a priority, leave it blank, select **Yes** for uncertainty and explain what is missing. The app saves each review in `review_work/stage1e/v1.0.0/reviewer-a.csv`, resumes at the first remaining case on a fresh session, and offers a CSV download. For a second independent review, use `--reviewer b` and, if both local instances run simultaneously, add `--server.port 8502` before the standalone `--`. The two files work with `python -m scripts.stage1e_agreement`.

Add `--dataset legacy` after the standalone `--` to open the [earlier holdout](../../benchmark/held_out/v1.0.0/README.md). Stage 3B evaluated the Stage 1E cases. Its results tab shows their provisional labels.

This release contains **200 entirely synthetic cases**, observed on **2026-11-15**, generated with seed **20261115**. It follows [rubric 0.1.0](../../rubric.md) and the [policy research catalog](../../policy/maryland_magi_rules.json). The user's instruction to complete the next step authorized generation under the Stage 1B rubric. It does not resolve policy research gaps or establish independent label validation.

No Jev, LLM, model evaluation, frontend integration, database access or provider calls are involved. Existing application demo data and runtime rules are unchanged. No private beneficiary records were used. Geographic place names are real Maryland localities; all beneficiary facts and circumstances are invented.

## Release files

Files are in [v0.1.0](v0.1.0/):

| File | Purpose |
| --- | --- |
| `cases.jsonl` | Structured facts: `case_id`, `record`, `operational_facts` |
| `narratives.jsonl` | Only `case_id` and natural-language `narrative`; separate from all annotations |
| `annotations.jsonl` | Provisional priority, criterion IDs, rationale, versioned policy references, policy questions, human-review flags, scenario family and alternatives |
| `human_review_a.csv`, `human_review_b.csv` | Independently fillable blind review sheets; narratives included, proposed labels/rationales omitted |
| `disagreements.csv` | Case IDs and blank columns for reviewer judgments and adjudication; no fabricated agreement |
| `manifest.json` | Fixed seed, versions, input/output SHA-256 hashes, design and unresolved assumptions |
| `validation_report.json` | Counts, rule-reference coverage, checks and limitations |

The `record` inside each structured row conforms to the Stage 1A case-schema keyword subset. `operational_facts` holds the synthetic active task, supplied clock basis, reported coverage status, access event dates, extensions and material factual issues needed by the priority rubric. These are not extra fields silently added to the Stage 1A schema. Annotation-only data lives in the separate file.

All eligibility conclusions are **`not_determined`**. Priorities are reproducible operational suggestions, not independently validated ground truth, clinical triage, eligibility decisions or coverage-loss probabilities.

## Reproduce and validate

From the backend root, using the existing environment:

```bash
cd /home/bsen/hlth/cipprojs/cvrg
.venv/bin/python -m scripts.validate_maryland_dataset
.venv/bin/python -m pytest tests/test_maryland_dataset.py -q
```

Reproduce into a **new/empty directory**, preserving existing review work:

```bash
.venv/bin/python -m scripts.generate_maryland_dataset \
  --seed 20261115 --output /tmp/cvrg-md-reproduction
.venv/bin/python -m scripts.validate_maryland_dataset /tmp/cvrg-md-reproduction
diff -r datasets/maryland_magi_adults/v0.1.0 /tmp/cvrg-md-reproduction
```

Use a fresh output path if that directory already exists. Generation refuses to overwrite any nonempty output directory. The same seed and identical source inputs produce identical release files, including CSVs and manifests. A different seed changes examples but preserves the designed scenario counts. Changing the rubric, policy catalog, schema or generator requires a reviewed new release and new hashes, rather than silently reusing these labels.

The validator uses only the standard library. It validates every assertion keyword used by the existing schema, including nested types, required/unknown fields, enums, dates, patterns and minima; unsupported assertion keywords fail closed. It is **not a general Draft 2020-12 implementation**. It also checks joins, income arithmetic, household membership, evidence pointers, chronology, supported operational triggers, annotation leakage, blank review sheets and file integrity. This is data validation, not predictive evaluation or legal certification.

## Recorded validation results

- **200 cases:** 50 applications and 150 renewals.
- **P1_URGENT: 46 (23%); P2_PRIORITY: 98 (49%); P3_ROUTINE: 56 (28%).**
- **90 cases** have special human-review flags; all 200 labels still await independent review.
- **22 of 24 current research rules referenced**; 3 future entries excluded. Two current rules are not exercised.
- **17 tests passed**, including byte-for-byte regeneration, preservation of review work, deadline boundaries, extension replacement, and rejection of tampered/contradictory records and narrative annotation leakage.

These are artifact-validation results, not model-performance metrics.

## Design and coverage

Twenty scenario families contribute ten records each. They cover renewal proof/review deadlines, application processing, current coverage gaps, medication/care billing barriers, procedural reconsideration, cent-level income boundaries, variable income, conflicting records, marriage/spouse changes, housing/language barriers, missing deadlines, confirmed extensions, electronic verification, automatic renewal questions, included/excluded income components, zero income and citizenship/immigration verification opportunities.

Generation is deliberately stratified and shuffled before case IDs are assigned; case IDs do not encode label or family. No split into training/test sets is supplied. Closely related templates and repeated scenarios make random splits susceptible to leakage; any later evaluation must design independent held-out scenarios and human-reviewed labels before claiming generalization.

Policy coverage means **rules cited by annotations**, not independently proven legal correctness. The report lists counts per rule. The three future-policy entries are excluded. The no-assets-test rule `MD-A04` and dependent-exception rule `MD-H02` are not exercised; this release does not claim exhaustive policy coverage. Adults are 21–64, nonpregnant, without Medicare, and primarily modeled as single adults or adults with co-resident spouses. Household sizes beyond two, children, pregnancy/postpartum and parent/caretaker pathways need additional reviewed scenarios. Counts and omissions are intentional and visible.

## Independent review and disagreements

1. Copy `human_review_a.csv` and `human_review_b.csv` to separate reviewer work folders. Keep the release baseline untouched: integrity checks intentionally detect edited baseline files.
2. Give each reviewer the rubric, the policy findings/open questions and their own review sheet. Withhold `annotations.jsonl`, validation label counts and the other reviewer's judgments until they finish. Review sheets include no generator labels, scenario family or labeling rationale.
3. Reviewers fill `reviewer_id`, `priority_label` (`P1_URGENT`, `P2_PRIORITY`, `P3_ROUTINE`, or `ABSTAIN`), `human_review_required` (`true`/`false`), reason codes, their own rationale, optional confidence and `reviewed_at`. `ABSTAIN` is a human-review response, not a fourth generated priority.
4. Join completed sheets by `case_id` into a **working copy** of `disagreements.csv`. Record priority disagreements, review-flag disagreements and abstentions separately, even when generated labels agree with one reviewer. Do not fill missing judgments with model or generator labels.
5. An adjudicator records `adjudicated_label`, `adjudicated_review_flag`, `resolution_rationale` and timestamp without overwriting either independent judgment. Unresolved cases remain unresolved. Comparison/aggregation tooling and model evaluation are outside this stage.

The release contains blank review/adjudication fields because **no independent review has occurred**. A generator's special-review flag does not substitute for review of all records.

## Narrative separation

`narratives.jsonl` is the future model-input source; only the value of `narrative` should be used as classification text. Keep `case_id` solely as an external join key. Do not concatenate annotations, policy rule IDs, priorities, rationales, scenario names, generation strata or review judgments into that text. No Jev request/export adapter is implemented now.

Narratives are rendered directly from structured facts with three opening variants. They retain amounts, dates, discrepancies, pending work and relevant access circumstances. They are template-based summaries, not genuine beneficiary statements or independent human-authored notes. This limits linguistic realism and can make prioritization easier than real casework.

## Unresolved assumptions

- Exact cent-level threshold rounding (Q01) and variable-income budgeting (Q02) remain unresolved; affected financial totals/eligibility are not fabricated. A comparison near a published amount is not a benefit decision.
- Unknown verification deadlines remain unknown (Q04). Their provisional P2 label reflects material processing uncertainty; a supported urgent deadline could change the label.
- LPR waiting-period exceptions remain unresolved (Q06). Recorded coverage/status-opportunity facts do not certify otherwise-eligible status or waive substantive immigration requirements.
- Individual notice/extension dates are supplied synthetic scenario facts, not newly invented universal statutory time limits. The snapshot retains original and replacement dates separately.
- Fixed-date observations do not implement 2027 rules. Some historical notice facts precede the current policy window; they are scenario history, not a claim that every historical policy was independently reverified.
- Operational 7-/30-day bands and the current-coverage-gap trigger are rubric judgments. Approving this release does not make them statutory requirements.
- No group fairness, clinical accuracy, population prevalence, independent legal verification or classification performance has been measured.

Stage 1C ends with these artifacts. **Do not begin Jev integration or model evaluation without a new explicit instruction.**
