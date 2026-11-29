# CoverageSignal Stage 3D logic-based validation

This release contains 200 new, deterministic synthetic cases and the frozen Stage 3B pipeline’s responses. Reference priorities were assigned by Python from structured synthetic facts under rubric v0.2.0. They are provisional synthetic labels. The results do not validate human agreement, actual Medicaid eligibility or operational performance in a real caseworker queue.

- [Generator](generator.py), [cases](cases.jsonl), [manifest](manifest.json) and [dataset quality report](dataset_quality_report.md)
- [Results](validation_report.md), [metrics](metrics.json), and [confusion matrices](confusion_matrices.png)
- [Jev](predictions_jev.csv) and [GPT-4o-mini](predictions_llm.csv) case-level predictions
- [Disagreements](disagreements.csv), including reference days, extracted days, model reasons and narratives
- [Exact prompts and shared evidence](execution_inputs.json). Raw JSONL checkpoints retain provider responses and retry information.

## Reference method and provider boundary

The generator defines administrative facts, renders a short narrative, selects dated Maryland policy context and computes winning criteria from facts with the existing deterministic rubric. The generated file preserves facts and reference metadata for local scoring. The runner passes only narrative and assessment date to the frozen extractor. Both model requests use the resulting same facts and policy context. The payload excludes the original hidden structured facts, references, rationales and contrast or family identifiers.

The returned models are `jev-1.14.0` and `gpt-4o-mini-2024-07-18`. The original Stage 3B request alias and all frozen instructions, thresholds, code and provider settings were verified before the run. Raw decisions remain separate from deadline overrides and review routing. The first request per provider also serves as connectivity validation. Requests checkpoint incrementally and reuse Stage 3B’s bounded transient-error retries.

## Reproduce offline

From the CoverageSignal project root, run `python -m scripts.run_stage3d --freeze-only` to verify the existing frozen inputs. Run `python -m scripts.run_stage3d --report-only` to reproduce the reports from the saved responses. The live runner is `python -m scripts.run_stage3d` and may incur API charges when checkpoints are absent. It skips matching completed case checkpoints.

Earlier datasets, reports and the frozen Stage 3B configuration are verified by hash. This release is local and has not been published.
