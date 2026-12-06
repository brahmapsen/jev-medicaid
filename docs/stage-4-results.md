# Stage 4 historical Jev evaluation

This historical evaluation covers document classification and follow-up suggestions. The caseworker-priority benchmark has its own reports.

## Live Jev evaluation

Dataset jev-synthetic-v1 has 10 document examples and 8 follow-up examples. All 18 received real provider results. Results: **17/18 expected labels matched (94.4%)**, document type 10/10, follow-up 7/8; **one Uncertain label**, **six human-review routes**, **zero unevaluated responses**.

The preserved disagreement is route-07: expected Contact beneficiary for an approaching-deadline example, returned No immediate action. Expected labels were not changed to fit the model. Deterministic actions remain available independently of Jev's suggestion. [Full live results](stage-4-evaluation-live.json), [explicit mock results](stage-4-evaluation-mock.json).

This is a tiny hand-labeled fictional sample, not production-level accuracy, representative sampling or an official Medicaid routing standard. Mock results evaluate demo heuristics, not AI. Broader evaluation and stakeholder review are necessary before operational reliance.

Run the credential-free mock with `uv run python -m scripts.evaluate_jev`. The historical live command adds `--live` and requires `TYPESAFE_API_KEY`.
