# Stage 3F-A Jev downgrade diagnosis

This offline audit is limited to Stage 3E-C cases with a provisional P2 reference and a raw Jev P3 choice. It joins the original Stage 3D cases, the Stage 3E-C saved pre-wrapper inputs, and the raw Jev checkpoints. It verified each selected payload hash and reproduced the reference priority and review routing from frozen code and saved evidence. No wire-level request body or provider-side echo was available. No code, model inputs, settings, references or earlier reports were changed. No model was called.

| Artifact | Contents |
| --- | --- |
| [Summary](summary.md) | Findings and review priorities |
| [Case analysis CSV](case_analysis.csv) | The 17 narratives, synthetic facts, extracted facts, policy context, original outcomes and diagnoses |
| [Case analysis](case_analysis.md) | Substantive rubric and evidence checks for all 17 |
| [Root cause summary](root_cause_summary.md) | Criterion denominators, secondary gaps and model-rationale limitations |
| [Routing audit](routing_audit.csv) | Frozen routing reproduction for every case |
| [Suggested fixes](recommended_fixes.md) | Evidence, benefit, risks and proposed tests |
| [Manual review sample](manual_review_sample.csv) | Ten representative cases with original narratives, synthetic reference facts and blank reviewer fields |

## Review sample handling

The sample contains four T4 and six T2 cases, including all five contributing families. The stored reference facts are synthetic. The sample contains no generator labels, provider outputs or adjudicated ground truth. For an independent narrative-only judgment, hide the reference facts column until after the first review.

## Source records

Read the [frozen Stage 3D cases](../../../stage3d/v1.0.0/cases.jsonl), the [Stage 3E-C saved inputs](../../../stage3e/safety_patch/v1.0.0/execution_inputs.json), the [same-run raw Jev responses](../../../stage3e/safety_patch/v1.0.0/raw_jev.jsonl) and the [freeze manifest](../../../stage3e/safety_patch/v1.0.0/manifest.json) by case ID. Use the raw priority to select downgrades. Compare each saved payload hash and read the criterion and review answers independently. The [prior clock diagnosis](../../../stage3e/diagnosis/v1.0.0/README.md) supplies historical context.
