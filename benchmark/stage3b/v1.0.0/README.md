# CoverageSignal Stage 3B development pipeline v1.0.0

This package freezes one candidate designed from the Stage 3A analysis before the provider run. The 300 Stage 1E cases were already evaluated in Stage 2. Results measure internal agreement with provisional deterministic references. The stratified split and the exploratory exclusion of flagged cases support diagnosis and do not create an untouched evaluation cohort.

- [Pipeline design](pipeline_design.md), [policy applicability](policy_applicability_report.md) and [fact extraction audit](fact_extraction_audit.csv)
- [Development results](development_results.md), [machine-readable metrics](metrics.json), [confusion matrices](confusion_matrices.png) and [routing analysis](routing_analysis.md)
- [Flagged-case worksheet](flagged_case_review.csv) for the 97 distinct Stage 3A cases. Some cases have more than one issue.
- [Frozen manifest](frozen_manifest.json), [provider configuration and exact prompts](model_configurations), and [stratified split](split.json)
- Provider checkpoints `raw_jev.jsonl` and `raw_llm.jsonl` retain both raw priority and final recommendation, with evidence and routing reasons.

From the project root, run `python -m pytest -q tests/test_stage3b_pipeline.py` for offline behavior checks. `python -m scripts.run_stage3b --offline` reconstructs configuration and payload hashes without model calls. It rejects changes to the frozen candidate. The explicit live command is `python -m scripts.run_stage3b`, which resumes case checkpoints for unchanged hashes. A run with missing checkpoints will make paid calls.

The input and output artifacts from the earlier stages remain in their original locations. The new pipeline is scoped to this development package. It is not a change to the deployed application.
