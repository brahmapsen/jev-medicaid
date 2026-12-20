# Instructions for coding agents

This repository preserves a **completed, published** synthetic Maryland Medicaid caseworker-priority benchmark. Stage 3G ended at a failed preprocessing safety gate before inference. Neither provider received a request. Treat the stop as the final research outcome.

## Read first

1. [README](README.md) for project identity and publication.
2. [Status](STATUS.md) for results, safety stops and limitations.
3. [Goals](GOALS.md) for the research boundaries.
4. [Architecture](ARCHITECTURE.md) for data flow, tests and offline verification.
5. [Plans](PLANS.md) for historical milestones and reused stage names.
6. [Decisions](DECISIONS.md) for rationale and trade-offs.

Follow the links to the release involved in the task. Historical proposals, approval notes and live commands do not authorize a new run.

## Maintenance boundaries

- Start with `git status --short`. Preserve unrelated work. Keep documentation changes separate from research artifacts.
- Leave completed stages closed. Do not retry Stage 3G, tune its gate or change the held-out corpus to make a check pass.
- Preserve versioned releases under `benchmark/`, including generators, prompts, model settings, schemas, manifests, cases, checkpoints, predictions, metrics and reports. Frozen hashes also cover files outside release directories.
- Preserve `datasets/`, `evaluation/`, `predictions/`, `policy/`, the original [rubric](rubric.md), historical reports in `docs/` and the dependency lock during routine documentation work.
- Inspect dependencies before changing shared modules in `app/`, `benchmark/` or `scripts/`. Check the [3G freeze](benchmark/stage3g/v1.0.0/frozen_pipeline_manifest.json) and relevant release manifests. Report integrity mismatches. Never refresh hashes or weaken tests to hide drift.
- New research or provider execution requires explicit separate authorization. Smoke runs can also make paid calls. Keep credentials private and never introduce real beneficiary data.
- Use a fresh temporary directory outside the repository for disposable output. Stage runners and generators can write directly into historical locations.

## Local checks

Use Python 3.13 as in [CI](.github/workflows/test.yml). The [package metadata](pyproject.toml) permits Python 3.12 or newer. From the repository root, install the locked development environment when needed. Dependency installation may require network access.

```sh
uv sync --locked --group dev
```

For ordinary offline testing in the prepared environment use the CI test command.

```sh
LANGSMITH_TRACING=false uv run --no-sync pytest -q
```

The [test fixture](tests/conftest.py) clears ambient provider settings and disables tracing. No provider credentials are required. The default marker selection excludes only the two historical byte-for-byte replay tests in the [earlier holdout](tests/test_held_out_benchmark.py) and [1E](tests/test_stage1e_benchmark.py) suites. Other tests in those modules remain active.

For historical release replay use a separate checkout of `b9416b7`. The original manifests fingerprint the former settings and lockfile. Keep the current checkout and assertions intact.

For documentation-only work prefer link checks, source comparisons and the [read-only integrity check](ARCHITECTURE.md#offline-verification). To exercise the original reporting path offline when requested, use mock mode with a fresh destination.

```sh
output_dir=$(mktemp -d) &&
uv run --no-sync python -m scripts.evaluate_priority --mode mock --prepared evaluation --output "$output_dir"
```

Mock data demonstrates reporting behavior only. The [evaluation guide](evaluation/README.md) distinguishes those fixtures from the approved historical comparison.

## Research and documentation conventions

- Cite the versioned report and check numerical claims against saved records. Use relative links. Identify the corpus, denominator and whether a result concerns development, new cases, regression or retrospective analysis.
- Distinguish raw choices, routed recommendations and accepted priorities. Keep synthetic reference agreement separate from human validation, eligibility determinations and operational performance.
- Distinguish 3E-B's partial live run from 3G's zero-request stop. Never assign 3G model scores, latency or inference costs.
- Use [Status](STATUS.md) for outcomes and [Plans](PLANS.md) for chronology. Preserve original reports when adding context. Record an unknown rationale as unknown.

## Before finishing

Inspect `git status --short`, `git diff --check` and the full intended changes, including untracked files. Verify links and any affected frozen hashes. Report what changed, checks actually performed and remaining limits. Leave commits and pushes to explicitly authorized tasks.
