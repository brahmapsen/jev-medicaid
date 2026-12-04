# Medicaid Caseworker Triage — Jev Benchmark

## Project overview

This benchmark compares Jev and GPT-4o-mini on prioritizing synthetic Maryland Medicaid application and renewal narratives for caseworker review. It supports review prioritization. Eligibility decisions are outside its scope.

## Classification task

- **P1 — Urgent.** Handle a supported near-term or overdue coverage-critical action, current coverage gap, or time-critical access barrier.
- **P2 — Priority.** Address an approaching coverage-critical deadline, a material processing or access barrier, or an outstanding required correction.
- **P3 — Routine.** Handle ordinary pending work.

The [classification rubric](benchmark/stage1e/v1.0.0/frozen/rubric.md) defines the criteria and human-review triggers.

## Benchmark artifacts

| Artifact | Location |
| --- | --- |
| Stage 3D generator and synthetic cases | [Python generator](benchmark/stage3d/v1.0.0/generator.py) · [Dataset](benchmark/stage3d/v1.0.0/cases.jsonl) |
| Classification rubric | [Frozen rubric v0.2.0](benchmark/stage1e/v1.0.0/frozen/rubric.md) |
| Jev prompts | [Priority](benchmark/stage3b/v1.0.0/model_configurations/jev_priority.txt) · [Criterion](benchmark/stage3b/v1.0.0/model_configurations/jev_criterion.txt) · [Review](benchmark/stage3b/v1.0.0/model_configurations/jev_review.txt) |
| GPT-4o-mini prompt | [System prompt](benchmark/stage3b/v1.0.0/model_configurations/llm_system.txt) |
| Model configurations | [Provider settings and schemas](benchmark/stage3b/v1.0.0/model_configurations/providers.json) |
| Stage 3D evaluation | [Validation report](benchmark/stage3d/v1.0.0/validation_report.md) |
| Stage 3E safety patch | [Regression results](benchmark/stage3e/safety_patch/v1.0.0/validation_report.md) |
| Stage 3F error analysis | [P2-to-P3 diagnosis](benchmark/stage3f/jev_p2_p3_diagnosis/v1.0.0/root_cause_summary.md) |

## Experimental history

- **Original benchmark.** The original 200-case dataset supplied a 40-case exploratory test and later an [all-case retrospective](benchmark/original_200/v1.0.0/benchmark_report.md).
- **Stages 1D and 1E — dataset development.** Stage 1D clarified the rubric and introduced development cases. Stage 1E froze a separate 300-case corpus, which Stage 2 evaluated.
- **Stages 3A and 3B — diagnosis and pipeline development.** Stage 3A analyzed Stage 2 errors. Stage 3B developed narrative evidence extraction and routing on the previously evaluated cases.
- **Stages 3C and 3D — validation.** Each evaluated the frozen Stage 3B pipeline on a newly generated synthetic corpus.
- **Stage 3E — diagnosis and regression.** Deadline diagnosis informed an extractor revision. A negative control stopped the first regression run. The safety patch was evaluated on the same Stage 3D cases.
- **Stage 3F — diagnosis.** The saved safety-patch results were analyzed for Jev predictions that moved P2 reference cases to P3.

## Repository structure

| Path | Contents |
| --- | --- |
| `benchmark/` | Versioned releases, prompts, saved responses, predictions, metrics, diagnostics, and reports |
| `datasets/`, `evaluation/`, `predictions/` | Original data, exploratory evaluation, and early prediction records |
| `policy/`, `rubric.md` | Policy research, schemas, and original rubric |
| `scripts/`, `tests/` | Generators, runners, scoring, and tests |
| `app/core/`, `app/services/`, `app/schemas/` | Configuration, classifier adapters, and schemas used by benchmark runners |
| `pyproject.toml`, `uv.lock` | Python dependencies |

## Current limitations

All benchmark cases are synthetic. Reference labels are provisional and independent human labeling is pending. The benchmark has no demonstrated performance on real Medicaid beneficiary data. Its scope is caseworker review priority.

## Author

Brahma Sen · CoverageSignal AI
