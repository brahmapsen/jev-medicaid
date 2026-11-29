# CoverageSignal AI: Jev vs. LLM benchmark

**Exploratory agreement with provisional synthetic labels.**

## 1. Dataset and limitations

200 fictional Maryland MAGI adult cases: 50 applications, 150 renewals. This output uses 40 identical case IDs for both classifiers. Templates are repetitive; cases do not represent population prevalence. Children, pregnancy, alternate pathways and two current rules are not fully exercised.

## 2. Label validation status

References are generator-assigned operational priorities under rubric 0.1.0, not independent expert judgments. Structural consistency is not validation. These numbers measure synthetic-label agreement, not clinical, real-world operational or eligibility accuracy.

## 3. Methodology

Fixed seed 20261115; 14 connected template groups; development/test distributions: `{"development": {"P1_URGENT": 36, "P2_PRIORITY": 78, "P3_ROUTINE": 46}, "test": {"P1_URGENT": 10, "P2_PRIORITY": 20, "P3_ROUTINE": 10}}`. Generator branches and >=0.94 literal/masked trigram similarity are grouped before stratification. No selected near-duplicate pair or template group crosses the split. Known live-exposed groups are development-only.

Test scenario families: `{"extended_deadline": 10, "reconsideration": 10, "threshold_boundary": 10, "variable_income": 10}`. This limited set cannot assess every policy/workflow pattern.

Audit: 0 exact duplicate pairs, 120 near-duplicate pairs, 0 contradictory identical-text label pairs. Masked near pairs with differing labels: 18; changed dates/amounts may intentionally change priority.

**Possible contamination:** rubric and generator share a design history; cases were inspected before splitting, including manually inspected examples now in the exploratory test split (listed in data_audit.json). No evidence of classifier fine-tuning or Jev prompt tuning against all labels, but this is not a prospectively blind test. Freeze prompts and create a fresh, independently reviewed holdout.

Model inputs contain only narrative and assessment date plus the same rubric definitions. The Jev implementation is frozen. LLM uses structured output, temperature=0 and zero retries; deterministic settings do not guarantee identical cloud outputs. Jev confidence is provider-reported; LLM confidence is self-reported. Neither is calibrated in this work, and a shared numeric threshold does not establish comparability.

Denominators: all selected cases for raw-choice accuracy, recall and coverage, including missing/API errors. Abstained raw choices remain in raw metrics. Confusion matrices include NO_PREDICTION. Accepted accuracy excludes all review/abstention routes; empty denominators are null. Macro F1 includes all three classes; zero-division class scores are zero. p95 latency uses linear interpolation over attempted calls including failures.

## 4. Jev vs. LLM results

| Measure | Jev | LLM |
| --- | ---: | ---: |
| overall_accuracy | 0.9750 | 0.7500 |
| macro_f1 | 0.9756 | 0.6000 |
| high_confidence_coverage | 0.5000 | 0.2500 |
| accepted_coverage | 0.0000 | 0.0000 |
| accuracy_on_accepted_predictions | N/A | N/A |

### JEV class-level results

| Priority | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| P1_URGENT | 0.9091 | 1.0000 | 0.9524 | 10 |
| P2_PRIORITY | 1.0000 | 0.9500 | 0.9744 | 20 |
| P3_ROUTINE | 1.0000 | 1.0000 | 1.0000 | 10 |

Human-review rate: 1.0000; abstention rate: 0.5000. API errors: 0; missing predictions: 0.

### LLM class-level results

| Priority | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| P1_URGENT | 1.0000 | 1.0000 | 1.0000 | 10 |
| P2_PRIORITY | 0.6667 | 1.0000 | 0.8000 | 20 |
| P3_ROUTINE | 0.0000 | 0.0000 | 0.0000 | 10 |

Human-review rate: 1.0000; abstention rate: 0.7500. API errors: 0; missing predictions: 0.

## 5. Urgent-case misprioritization and error analysis

JEV: P1→P3 0/10 (0.0000%); P1→P2 0; P1 without valid prediction 0; accepted P1→P3 0.

LLM: P1→P3 0/10 (0.0000%); P1→P2 0; P1 without valid prediction 0; accepted P1→P3 0.

Error review tags: `{"extension_replaces_original_deadline": 10, "income_boundary_ambiguity": 1}`.

Tags describe scenarios, not proven failure causes. Inspect deadlines/extensions, submitted versus missing evidence, conflicting income, and actual versus assumed coverage gaps. Mock tags demonstrate the pipeline and cannot establish recurring provider failure patterns. The observed associations from this approved run are summarized below; human review is still required to validate causal explanations.

## 6. Latency and cost

JEV: median 194.3756 ms; p95 446.1969 ms; estimated USD/1,000 attempted cases 0.1715. Billed cost is unknown. Estimates use reported tokens and configured public rates, not account invoices.

LLM: median 1010.4496 ms; p95 1618.8326 ms; estimated USD/1,000 attempted cases 0.3091. Billed cost is unknown. Estimates use reported tokens and configured public rates, not account invoices.

Preflight estimated total for the full paired held-out run: **$0.0322**; conservative planning allowance **$0.1653**. See `cost_estimate.json` for token assumptions, rates, model names and approval hash. These are not billing guarantees.

## 7. Recommendations

1. Obtain independent blinded labels/adjudication before treating references as ground truth.
2. Generate a new held-out set with unseen scenario templates after freezing both prompts.
3. Approve cost before paid benchmark execution; keep all failures visible.
4. Tune prompts/thresholds only on development data, then evaluate once on the test split.
5. Calibrate/validate each model’s confidence separately; inspect urgent false-low routes before deployment.
6. Expand policy populations, household sizes, linguistic diversity and ambiguous cases after policy review.
7. Group-aware resampling/uncertainty analysis and subgroup checks are future work; 40 related test cases do not support strong generalization claims.

No frontend changes, publishing or automatic deployment were performed.

## Observed patterns from this approved run

All 40 paired cases completed, with no API errors or missing predictions. Jev matched 39/40 provisional references (97.5%); the LLM matched 30/40 (75%). These are raw-choice agreements, including abstained choices.

The LLM's ten disagreements are all confirmed-extension scenarios: the provisional reference is P3_ROUTINE, while the LLM selected P2_PRIORITY. This associates disagreement with extension handling, but the model did not return rationales, so the causal explanation is not established. Jev's one disagreement is a boundary-income scenario, selecting P1_URGENT for a P2_PRIORITY reference. Neither model selected P2 or P3 for any of the ten P1 reference cases; those ten all belong to the same reconsideration family.

Both models predicted a rubric special-review requirement for **all 40 cases**, including high-confidence choices. Jev abstained on primary confidence/tie handling for 20 cases; the LLM abstained for 30. Neither model had any automatically accepted route, so accepted-prediction accuracy is undefined (null), not zero. Raw agreement does not demonstrate usable autonomous routing or calibrated confidence.

Estimated token-based costs are $0.006858012 for Jev and $0.0123627 for the LLM, combined **$0.019220712**, under the approved $0.20 planning budget. Actual provider billed cost remains unavailable. No threshold, instructions or classifier code was changed after seeing these results.
