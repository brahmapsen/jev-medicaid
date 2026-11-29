# Stage 3D dataset quality report

Python created structured case facts, rendered the narratives and calculated the references with rubric v0.2.0. The generator used no model calls. All 200 rows passed pre-inference checks for sentence count, assessment date, task status, clock facts, access or barrier facts, policy scope, rubric reproduction and forbidden label text. Two generation passes returned identical records before the freeze.

The release contains 40 cases with one audited scenario tag and 160 with multiple tags. It includes 24 applications and 176 renewals. All use the frozen catalog observation date of November 15, 2026. Work-reporting exception questions are prospective and establish no current obligations. The current coverage interruptions are explicit case records. The dataset assigns no eligibility determinations or unsupported future consequences.

## Controlled contrasts

The 66 groups each hold the case mechanism, wording format and contact-log date constant across the three priorities. In 21 groups the winning criterion changes with the operative time band while the task remains open. Other groups vary evidence such as task completion with a separate filing task, interruption versus conflicting or active coverage, and an unresolved communication barrier versus a working alternative. Some of these change more than one linked fact. The two additional cases bring the priority totals to 67, 66 and 67.

| Format | P1 | P2 | P3 |
| --- | ---: | ---: | ---: |
| action_date | 22 | 22 | 23 |
| agency | 22 | 22 | 22 |
| by_date | 23 | 22 | 22 |

## Prior data and duplicate screening

| Earlier source | Rows |
| --- | ---: |
| previous_holdout | 300 |
| stage1b | 15 |
| stage1c_exploratory | 200 |
| stage1d | 30 |
| stage1d_audit | 15 |
| stage1e | 300 |
| stage3c | 200 |

| Check | Comparisons | Highest similarity | Flags |
| --- | ---: | ---: | ---: |
| Narrative masked trigrams | 212,000 | 0.1754 | 0 |
| Pending action masked bigrams | 206,000 | 0.2632 | 0 |

The similarity threshold was 0.45. The audit found zero exact cross-set narrative duplicates and zero reused family IDs or exact reused pending-action text. These lexical checks can miss paraphrases. The operational patterns, including medication deadlines and competing renewal clocks, intentionally recur with different actions. Within this release, related contrast cases are intentionally similar and should not be treated as independent observations.

| Scenario tag | Cases |
| --- | ---: |
| application renewal deadlines | 24 |
| childcare caregiving | 48 |
| health access | 25 |
| household composition | 49 |
| housing instability | 37 |
| income changes verification | 78 |
| work exceptions exemptions | 24 |
| work status reporting | 75 |

See the [manifest](manifest.json) for counts by family, prior hashes, generator hash, seed and freeze timestamp.
