# Stage 3G Phase B dataset validation

**PASS.** Python generated and froze 200 cases on December 6, 2026 at 8:02 p.m. EST using reserved seed `2026120603`. One generation attempt produced the released set. No case was manually selected, replaced, or dropped. No LLM, generative AI service, or provider inference was used.

| Check | Result |
| --- | --- |
| Size and IDs | 200 examples, 200 unique IDs, zero ID collisions with earlier cases |
| Provisional references | 67 P1, 66 P2, 67 P3, identical to Stage 3D |
| Primary criteria | U1 58, U2 4, U3 5, T1 26, T2 16, T3 16, T4 8, R1 67, identical to Stage 3D |
| Case mix | 24 applications, 176 renewals, 66 matched three-priority contrast groups and two additional cases |
| Scenario and format counts | All eight scenario-tag counts and the per-priority wording-format counts match Stage 3D |
| Structured facts | All 200 passed Stage 3D field and observed type checks, narrative evidence checks, policy-scope checks, and independent recomputation from structured facts with the same rubric code |
| Provider input boundary | All 200 payloads assembled offline with the frozen extractor contain only narrative, assessment date, extracted facts and policy findings. The leakage check found no reference labels, criterion IDs, case IDs or contrast IDs |
| Exact prior overlap | Zero normalized narrative duplicates, exact pending-action matches or reused family IDs |
| Near-duplicate narratives | 0 flags in 252,000 comparisons against 1,260 prior narratives. Highest masked word-trigram Jaccard similarity **0.2500**, below the existing **0.45** threshold |
| Near-duplicate pending actions | 0 flags in 246,000 comparisons. Highest masked word-bigram Jaccard similarity **0.214286**, below **0.45** |

The overlap inventory includes the original corpus, the separate 300-case holdout, Stage 1B examples, Stage 1D audit and release, Stage 1E, Stage 3C, and Stage 3D. Stage 3E reused Stage 3D, and the original retrospective reused the original corpus. Lexical overlap checks do not establish semantic independence. The matched cases share templates.

## Generation and label derivation

The [Stage 3G generator](generator.py) reuses the unchanged Stage 3D structured case construction and matched-group design. It assigns new administrative scenario families, pending actions, and a narrative renderer. The seed controls choices of pending action, record channel, barrier circumstance, date wording, task-linked deadline and access-date offsets, separate proof clock offsets, contact dates, and final order. The assessment date remains November 15, 2026 for the frozen policy catalog. The seed varies details within each design slot while preserving class-defining time bands, coverage status, task state and reference criteria. This holds the measured design mix comparable. Relative difficulty for the models is unknown before evaluation.

The generator applies the frozen policy applicability and clock functions to the structured facts, then calls the existing rubric function to derive the provisional priority and criteria. It renders narratives separately from the generator-derived answers. No independent human labels were collected.

## Freeze

The offline invocation was `PYTHONPATH=. python -B benchmark/stage3g/v1.0.0/generator.py` from the repository root, using the interpreter recorded in [the Phase A freeze](frozen_pipeline_manifest.json). The generator refuses to overwrite a prior attempt. [The dataset manifest](manifest.json) records the generator, dataset and pipeline-manifest SHA-256 hashes. All 47 pipeline-freeze file hashes still match.

**Phase C awaits approval.** There are no inference results.
