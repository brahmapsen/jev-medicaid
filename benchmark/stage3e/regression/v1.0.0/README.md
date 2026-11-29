# Stage 3E-B extraction regression stopped at a safety failure

Do not resume this candidate. The regression was stopped after an offline negative control demonstrated that an unrelated appointment extension can be mistaken for an application processing deadline. The full same-case model comparison is incomplete. Earlier datasets and benchmark results were verified unchanged.

- [Offline extraction metrics](extraction_metrics.json) and [case-level regression](deadline_regression.csv)
- [Safety stop and checkpoint counts](safety_stop.json) and [diagnosis](validation_report.md)
- [Frozen specification](manifest.json) and [exact inputs and prompts](execution_inputs.json)
- [Targeted tests](test_results.txt) and [full suite](full_test_results.txt)

The existing Stage 3D cases were retained unchanged. The 46 targeted tests passed. The full repository suite had 196 passes and 47 skips, including database-dependent tests without an isolated PostgreSQL fixture. A supplemental negative control exposed a false urgency override outside the initial passing checks. Raw checkpoints are retained as partial evidence. Any in-flight requests at termination may be absent from those checkpoints.
