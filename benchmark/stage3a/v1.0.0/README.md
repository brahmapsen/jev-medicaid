# CoverageSignal Stage 3A diagnostics v1.0.0

This local audit reads the frozen Stage 1E release and the existing Stage 2 run. It makes no provider calls and leaves the benchmark and pipeline unchanged. The CSVs contain private provisional labels and rationales. Keep them out of independent labeling materials.

| Artifact | Contents |
| --- | --- |
| [Input audit](audit_report.md) | What was reconstructed and verified, what was unavailable at the wire level, and which policy context was missing |
| [Classification error analysis](error_analysis.md) | P1 overlap, criterion and scenario breakdowns, and five evidence-supported problems |
| [Reference audit](reference_label_audit.csv) | Cases for human inspection, with one row per case and issue |
| [Routing analysis](routing_analysis.md) | Exact routing reason counts and verification from provider responses |
| [P1 disagreements](p1_disagreements.csv) | All 73 P1 cases missed by at least one model |
| [Recommendations](recommendations.md) | Changes proposed for a separately approved stage |
| [Case outcomes](case_outcomes.csv) and [diagnostic counts](diagnostic_counts.json) | Machine-readable joins and counts |

## Reproduce offline

From the CoverageSignal project root, run `python -m scripts.audit_stage3a`. The script checks all frozen Stage 1E output hashes, the Stage 2 runner hash, prompt provenance, all 600 saved case-input hashes, and routing against both sets of raw outputs. It recomputes label and rule-reference consistency from the saved structured facts and writes the three CSVs and the JSON counts. The Markdown documents interpret those checks and cite individual case records. Request hashes attest to the reconstructed pre-wrapper objects. The original HTTP request bodies were unavailable.
