# Stage 3G Phase A readiness

**Pipeline checks passed. Held-out dataset preparation is blocked.**

The freeze captures the Stage 3E-C extractor v1.1.0, rubric v0.2.0, policy catalog v0.1.0, model requests, schemas, prompts, confidence and routing settings, repository commit, Python version, installed dependencies and source hashes. The Stage 3E-C source and saved-artifact hashes checked against their historical manifests. All 200 historical Stage 3E-C payloads and all 400 provider routing records reproduced exactly after the database-independent cleanup. The effective GPT schema also matched the frozen schema. The targeted offline suites passed 86 tests with socket connections blocked. Pytest emitted two assertion-rewrite warnings for plugins already imported by the check. No proposed Stage 3F fix is part of the freeze.

The [Stage 3D generator](../../stage3d/v1.0.0/generator.py#L163) constructs all 200 entries before the only operation that uses its seeded RNG, `rng.shuffle(entries)`. Its renderer and label assignment use the already constructed case facts. IDs are then assigned from the fixed `MD-LOGIC-0001` through `MD-LOGIC-0200` range. A new seed would therefore reuse all 200 narratives and all 200 case IDs, along with the same scenario families and pending actions. This fails the existing cross-release overlap requirements once Stage 3D is included. The reserved seed `2026120603` did not appear in the tracked repo or its reachable history before this freeze. No cases were generated to establish the result.

Account-specific access to the exact models remains unverified. TypeSafe documents `jev-1.14.0`. OpenAI lists `gpt-4o-mini-2024-07-18` as deprecated and announces shutdown on January 14, 2027. Phase A used public documentation and historical checkpoints. [TypeSafe Jev release](https://typesafe.ai/blog/jev-1-14) · [OpenAI deprecation schedule](https://developers.openai.com/api/docs/deprecations)

An independent synthetic holdout needs approval for a generation change or a separately sourced synthetic corpus that passes the prespecified overlap criteria. Preserve the inference freeze in either case.
