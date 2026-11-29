# Stage 3A classification error analysis

Both models missed **46** P1 cases. Jev alone missed **26**, GPT-4o-mini alone missed **1** (MD-PUB-0045), and both got **27** right. The [P1 disagreement CSV](p1_disagreements.csv) lists all 73 cases missed by either model, with the original narrative, date calculation and rationale. All misses were P2 predictions on U1 deadline cases. Every U2 (current coverage gap) and U3 (coverage-blocked care) P1 was correctly classified by both models.

## Outcomes by reference criterion

Counts below show P1 / P2 / P3 raw model choices. The single reference criterion per case exhausts the 300 cases.

| Criterion | Cases | Jev | GPT-4o-mini |
| --- | ---: | ---: | ---: |
| U1 · Deadline | 84 | 12 / 72 / 0 | 37 / 47 / 0 |
| U2 · Addressable coverage gap | 8 | 8 / 0 / 0 | 8 / 0 / 0 |
| U3 · Coverage-blocked care | 8 | 8 / 0 / 0 | 8 / 0 / 0 |
| T1 · Deadline | 9 | 2 / 5 / 2 | 7 / 2 / 0 |
| T2 · Material uncertainty | 42 | 0 / 42 / 0 | 1 / 41 / 0 |
| T3 · Barrier | 32 | 8 / 24 / 0 | 8 / 24 / 0 |
| T4 · Pending change | 17 | 0 / 17 / 0 | 0 / 17 / 0 |
| R1 · Ordinary work | 100 | 0 / 50 / 50 | 9 / 80 / 11 |

## P1-to-P2 errors by scenario type

Scenario tags overlap. Counts for application/renewal deadlines include all P1 cases.

| Scenario tag | P1 cases | Jev errors | GPT-4o-mini errors |
| --- | ---: | ---: | ---: |
| Application or renewal deadlines | 100 | 72 | 47 |
| Childcare and caregiving | 30 | 28 | 20 |
| Health access | 16 | 0 | 0 |
| Household composition | 37 | 28 | 16 |
| Housing instability | 25 | 16 | 9 |
| Income changes and verification | 42 | 32 | 18 |
| Work exceptions and exemptions | 25 | 24 | 21 |
| Work status and reporting | 41 | 39 | 26 |

## Five evidence-supported problems

1. **The near-term deadline often lost to a competing P2 fact.** On all 72 of its missed U1 cases, Jev’s separate rationale Choice selected uncertainty (33), completion barrier (24) or record change (15). Both models chose P2 for MD-PUB-0005 (four-day recorded application target) and MD-PUB-0011 (seven-day renewal date with a childcare barrier). The rationale Choice gives corroborating evidence of which fact Jev selected, without revealing its internal decision process.
2. **Some GPT-4o-mini answers describe the urgent deadline and still output P2.** MD-PUB-0019, MD-PUB-0057 and MD-PUB-0152 explicitly describe unfinished coverage-critical work due in four, zero and six days, respectively, in the saved model rationale. MD-PUB-0045 applies a broad 30-day description to a six-day renewal clock separated from a later proof extension. These cases demonstrate an output-to-rubric inconsistency even when the date appears in the response.
3. **Some references depend on a clearer task link than the narrative shows.** All U1 dates are printed, and the structured clock calculation agrees on all 84. In MD-PUB-0022 the named action is to verify a SNAP source record and route a future work question. The separate ordinary renewal date does not expressly make that work inquiry a coverage-critical requirement. All 12 July 2027 P1 cases fell into work/exclusion templates and both models chose P2. Policy summaries were also absent in this cohort. The evidence supports auditing both task linkage and policy coverage, without attributing all misses to either one.
4. **Both models overused P2, including on routine references.** P2 was predicted on 210/300 (70.0%) Jev rows and 211/300 (70.3%) LLM rows versus 100/300 (33.3%) references. Of the 200 non-P2 references, Jev called 122 P2 (61.0%), and the LLM called 127 P2 (63.5%). Jev incorrectly elevated 50/100 P3 references, and the LLM elevated 89/100. Some narratives retain unresolved language in an otherwise resolved branch, as in MD-PUB-0004. That can explain ambiguity in individual cases, while an independent label review is needed to assess the scale.
5. **Special review saturated independently of classification.** Both providers explicitly chose review on all 300, including the 147 cases the generator did not flag for special review. The 0.85 comparison behaved as implemented. No review-specific reason was available from either provider, limiting diagnosis of the model output. See [routing analysis](routing_analysis.md).

## Model agreement and reference limitations

Jev and GPT-4o-mini agreed on the raw label for **209/300 (69.7%)** and disagreed for **91/300 (30.3%)**. Both were right on 117, both wrong on 103, only Jev wrong on 31, and only GPT-4o-mini wrong on 49. They agreed on the same wrong label in 92 cases. [All 300 outcomes](case_outcomes.csv) identifies the 103 both-wrong cases.

The audit reproduced the winning structured criterion and provisional label for **300/300** using the saved facts and existing rubric calculation. All recorded dates appeared in the narratives. The U2 narratives explicitly reported interruption and an available corrective action. U3 narratives explicitly reported blocked coverage-linked care and its date. Date presence alone does not establish that the described worker task is coverage-critical. The CSV flags 97 distinct cases for scoped inspection, including 21 deadline/task-link rows, 9 application-target linkage rows and 46 routine cases with potentially conflicting resolved/pending language. Policy-scope and review flags overlap and do not establish label errors. The rubric and reference labels remain unchanged pending human adjudication.

Sources [criterion table](../../stage1e/v1.0.0/frozen/rubric.md#L25), [clock and label calculation](../../../scripts/generate_stage1d_development.py#L28), [scenario wording](../../../benchmark/stage1e/scenarios.py#L107), [flagged reference cases](reference_label_audit.csv), [offline counts](diagnostic_counts.json).
