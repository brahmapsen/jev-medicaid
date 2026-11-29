# Stage 3E-C safety patch regression

This candidate uses the original frozen 200 Stage 3D cases and scores against their original provisional synthetic references. It is a same-case regression. The stopped Stage 3E-B checkpoints and all earlier benchmark artifacts were preserved.

- [Offline safety and extraction metrics](extraction_metrics.json)
- [Case-level deadline matches and extension links](deadline_regression.csv)
- [Frozen configuration, source hashes and safety gate](manifest.json)
- [Full test log](test_results.txt)
- [Saved pre-wrapper inputs and exact prompts](execution_inputs.json)
- [Model evaluation](validation_report.md), [metrics](metrics.json), [confusion matrices](confusion_matrices.png) and [disagreements](disagreements.csv)
- [Jev predictions](predictions_jev.csv) and [GPT-4o-mini predictions](predictions_llm.csv)

## Safety patch

An extension must identify the unfinished task and contain an affirmative source or a case fact explicitly recording replacement of the dated proof response. The extractor keeps extension evidence, linked task, original and replacement dates, and its disposition. It supersedes a date only for the same task. Appointment changes cannot establish an application processing clock. Completed, historical or future-effective extensions do not replace the current clock. An ambiguous extension can make the affected clock unresolved and route the case for review. Independent supported clocks remain available when the ambiguity is scoped to a different task.

The exact failing Stage 3E-B supplemental case is a permanent test with a positive processing counterpart. The [test module](../../../../tests/test_stage3e_safety_patch.py) also covers appointment rescheduling, conflicting dates, independent tasks, future effectiveness and missing sources. The full repository suite runs before freezing or model execution, with isolated-PostgreSQL-only tests skipped when no test database is configured.

## Reproduce

From the CoverageSignal project root, run `python -m scripts.run_stage3e_c --freeze-only` to verify the existing freeze and extraction gate. Run `python -m scripts.run_stage3e_c --report-only` to regenerate reports using saved predictions without provider calls. The live command is `python -m scripts.run_stage3e_c`. It checkpoints results in this release only and never reads stopped Stage 3E-B predictions as inputs. Missing live checkpoints would incur paid requests.

Jev `jev-1.14.0` and GPT-4o-mini `gpt-4o-mini-2024-07-18` were pinned by expected returned identifiers. The runner retains the GPT-4o-mini request alias and the frozen Stage 3B prompts, policy projection, confidence thresholds, urgency override and review-routing rules. Only extracted task and deadline evidence changed. Neither clinical severity nor Medicaid eligibility is evaluated by this package.
