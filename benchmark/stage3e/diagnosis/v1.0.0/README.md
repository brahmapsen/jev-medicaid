# Stage 3E-A deadline extraction diagnosis v1.0.0

This offline audit joins Stage 3D cases, saved evidence and raw provider responses by case ID. It verifies them against Stage 3B configuration and compares extraction evidence with the structured reference clock logic. Stage 3C is a comparison point. No source, dataset, configuration, prior artifact or prompt was changed. No inference was run.

- [Summary](summary.md), [wording comparison](wording_comparison.md) and [root causes](root_cause_report.md)
- [Deadline extraction audit](deadline_extraction_audit.csv) with all 200 case rows, including every current-action-date and agency-notice case
- [P1 error audit](p1_error_analysis.csv) with all 33 model-case misses, including raw prediction and saved evidence
- [Proposed regression tests](proposed_unit_tests.md) and [recommendations](recommended_fixes.md)

## Recheck offline

Use the [Stage 3D cases](../../../stage3d/v1.0.0/cases.jsonl), [saved inputs](../../../stage3d/v1.0.0/execution_inputs.json), and [Stage 3B configuration hashes](../../../stage3b/v1.0.0/configuration_sha256.json). Recompute each reference deadline by taking the earliest operative clock from the existing clock helper and compare it with the saved extracted date and candidate links. Calculate recall only for rows with a genuine reference deadline. Compare each provider’s raw choice with the reference priority and recompute routing from the saved extracted facts. The implementation and the primary category rules are described in the linked root-cause report.
