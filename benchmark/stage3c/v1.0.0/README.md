# CoverageSignal Stage 3C independent synthetic validation

This release evaluates the frozen Stage 3B pipeline on 200 new synthetic Maryland cases. The deterministic references have no independent human validation. Results and supporting artifacts are local.

- [Validation report](validation_report.md) and [summary](summary.md) compare both models and the Stage 3B development baseline.
- [Frozen cases](validation_cases.jsonl), [manifest](manifest.json) and [dataset validation](dataset_validation.md) describe the inputs, reference logic, timestamps and duplicate audit.
- [Jev predictions](predictions_jev.csv), [GPT-4o-mini predictions](predictions_llm.csv) and [disagreements](disagreements.csv) preserve case-level results.
- [Metrics](metrics.json), [confusion matrices](confusion_matrices.png) and [methodology](methodology.md) describe scoring, paired comparisons, policy provenance and reproduction.
- [Execution inputs](execution_inputs.json) contain the exact pre-wrapper evidence and prompts. Raw checkpoint files retain provider responses, retries and routing decisions.

Keep synthetic annotations and model artifacts separate from any independent reviewer packet.
