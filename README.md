# Medicaid Caseworker Triage — Jev Benchmark

## Project overview

This benchmark compares Jev and GPT-4o-mini on prioritizing synthetic Maryland Medicaid application and renewal narratives for caseworker review. It supports review prioritization. Eligibility decisions are outside its scope.

## Publication

This benchmark is featured in Eventum's Jev Builds series as Entry 010.

[Medicaid Caseworker Triage — Eventum Jev Builds](https://www.eventum.ai/jev-builds/medicaid-caseworker-triage)

## Project documentation

This published benchmark is complete. Stage 3G stopped at the preprocessing safety gate before either model received a request.

| Document | Purpose |
| --- | --- |
| [Final status](STATUS.md) | Recorded results, safety stops and limitations |
| [Research goals](GOALS.md) | Objectives, accomplishments and scope |
| [Historical roadmap](PLANS.md) | Completed milestones and dataset lineage |
| [Architecture](ARCHITECTURE.md) | Components, data flow and offline verification |
| [Decisions](DECISIONS.md) | Technical and methodological trade-offs |
| [Agent instructions](AGENTS.md) | Safe repository maintenance |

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
- **Stage 3G — stopped held-out evaluation.** The frozen Stage 3E safety-patch pipeline failed the deadline preprocessing gate on 200 newly generated cases. Neither model was invoked. [Final report](benchmark/stage3g/v1.0.0/validation_report.md)

## Repository structure

| Path | Contents |
| --- | --- |
| `benchmark/` | Versioned releases, prompts, saved responses, predictions, metrics, diagnostics, and reports |
| `datasets/`, `evaluation/`, `predictions/` | Original data, exploratory evaluation, and early prediction records |
| `policy/`, `rubric.md` | Policy research, schemas, and original rubric |
| `scripts/`, `tests/` | Generators, runners, scoring, and tests |
| `app/core/`, `app/services/`, `app/schemas/` | Provider settings, classifier adapters, and prediction schemas |
| `pyproject.toml`, `uv.lock` | Python dependencies |

## Setup and offline analysis

Use Python 3.13 and [uv](https://docs.astral.sh/uv/). The lockfile pins the Python dependencies. The benchmark requires no database or API server.

```sh
uv sync --locked --group dev
uv run --no-sync pytest -q
```

Read the saved reports and prediction CSVs under `benchmark/` for the recorded results. To exercise the evaluation and reporting path offline with mock predictions, use a fresh output directory:

```sh
output_dir=$(mktemp -d)
uv run --no-sync python -m scripts.evaluate_priority --mode mock --prepared evaluation --output "$output_dir"
```

The mock run makes no provider calls. Its output is separate from historical results.

The byte-for-byte replay tests in [the earlier holdout suite](tests/test_held_out_benchmark.py) and [the Stage 1E suite](tests/test_stage1e_benchmark.py) are excluded by default. Both original manifests fingerprint `app/core/config.py` and `uv.lock` from commit `b9416b7`. The current settings and lockfile were streamlined for the database-independent benchmark. To replay either historical release, use the original commit in a separate checkout. The published datasets, manifests, and replay assertions retain their original contents.

## Optional live inference

Configure `TYPESAFE_API_KEY` (or `EVENTUM_JEV_API_KEY`) and `OPENAI_API_KEY` through the environment or a private `.env` file. See [.env.example](.env.example) for provider settings and the [evaluation guide](evaluation/README.md) for supported live commands, fresh output paths, and the paired-run budget approval gate. Live provider calls incur charges.

## Current limitations

All benchmark cases are synthetic. Reference labels are provisional and independent human labeling is pending. The benchmark has no demonstrated performance on real Medicaid beneficiary data. Its scope is caseworker review priority.

## Author

Brahma Sen · Aradigm AI Inc.

## License

This repository is licensed under the MIT License. See [LICENSE](LICENSE) for details.
