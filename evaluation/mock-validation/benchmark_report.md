# CoverageSignal AI: Jev vs. LLM benchmark

**MOCK PIPELINE VALIDATION ONLY — NO REAL MODEL PERFORMANCE CLAIMS. Paid held-out run awaits cost approval.**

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
| overall_accuracy | 0.4000 | 0.3750 |
| macro_f1 | 0.3995 | 0.3505 |
| high_confidence_coverage | 0.9250 | 0.7000 |
| accepted_coverage | 0.6750 | 0.4250 |
| accuracy_on_accepted_predictions | 0.4074 | 0.1765 |

### JEV class-level results

| Priority | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| P1_URGENT | 0.3846 | 0.5000 | 0.4348 | 10 |
| P2_PRIORITY | 0.4667 | 0.3500 | 0.4000 | 20 |
| P3_ROUTINE | 0.3333 | 0.4000 | 0.3636 | 10 |

Human-review rate: 0.3250; abstention rate: 0.0750. API errors: 0; missing predictions: 0.

### LLM class-level results

| Priority | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| P1_URGENT | 0.2222 | 0.2000 | 0.2105 | 10 |
| P2_PRIORITY | 0.5714 | 0.4000 | 0.4706 | 20 |
| P3_ROUTINE | 0.2941 | 0.5000 | 0.3704 | 10 |

Human-review rate: 0.5750; abstention rate: 0.3000. API errors: 0; missing predictions: 0.

## 5. Urgent-case misprioritization and error analysis

JEV: P1→P3 1/10 (10.0000%); P1→P2 4; P1 without valid prediction 0; accepted P1→P3 1.

LLM: P1→P3 4/10 (40.0000%); P1→P2 4; P1 without valid prediction 0; accepted P1→P3 2.

Error review tags: `{"extension_replaces_original_deadline": 8, "income_boundary_ambiguity": 10, "income_budget_ambiguity": 10, "procedural_reconsideration": 9}`.

Tags describe scenarios, not proven failure causes. Inspect deadlines/extensions, submitted versus missing evidence, conflicting income, and actual versus assumed coverage gaps. Mock tags demonstrate the pipeline and cannot establish recurring provider failure patterns. Actual patterns require the approved held-out run and human case review.

## 6. Latency and cost

JEV: median 14.5000 ms; p95 19.0000 ms; estimated USD/1,000 attempted cases 0.0042. Billed cost is unknown. All timings/usage are fabricated fixtures in this report.

LLM: median 15.0000 ms; p95 19.0000 ms; estimated USD/1,000 attempted cases 0.0210. Billed cost is unknown. All timings/usage are fabricated fixtures in this report.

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
