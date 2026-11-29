# Stage 3D wording comparison

A genuine deadline is the earliest operative date tied to unfinished coverage-critical work, recomputed from saved structured facts. Selecting a valid later date while missing an earlier operative one counts as a miss. Assessment date was November 15, 2026 for all cases.

| Measure | Current action date | Agency notice | Completed by date |
| --- | ---: | ---: | ---: |
| Cases | 67 | 66 | 67 |
| Reference P1 / P2 / P3 | 22 / 22 / 23 | 22 / 22 / 22 | 23 / 22 / 22 |
| Genuine operative deadline | 64 | 63 | 64 |
| Days ≤7 / 8–30 / >30 among genuine deadlines | 19 / 10 / 35 | 19 / 8 / 36 | 20 / 8 / 36 |
| Correct reference date recognized as a candidate | 8/64 | 63/63 | 5/64 |
| Correct date linked, among recognized reference dates | 0/8 | 40/63 | 5/5 |
| Correct operative deadline extracted | **0/64 (0%)** | **40/63 (63.5%)** | **5/64 (7.8%)** |
| Wrong later date selected | 0 | 0 | 6 |
| Pending status extracted | 0/67 | 66/66 | 67/67 |
| Jev raw errors / routed to review | 32 / 67 | 13 / 41 | 9 / 63 |
| GPT-4o-mini raw errors / routed to review | 31 / 67 | 25 / 31 | 29 / 28 |

Overall exact-date recall was **45/191 (23.6%)**. The extractor reported 51 dates, including six wrong later dates. The nine cases without a reference clock included five completed corrections with separate routine filing and four applications lacking a signed receipt date. None of those nine received an operative date.

The formats bundle clock and task wording and contain different case families. The agency format uses “renewal response is due” and “Pending action for the worker.” The current-action format uses “The current action date is” and “Pending action:”. The by-date format uses “be completed by” and the recognized fallback “still needs to”. Application and proof-extension sentences can match existing date patterns across formats. The model-error comparison is observational. It does not isolate wording effects.

All cases used the frozen catalog observation date. Work-reporting references were prospective. The extraction branch does not call the policy applicability helper to link deadlines. Stage 3C recorded a structured-date match in all 200 cases, which reinforces the concern about sensitivity to corpus presentation.

Sources [case-level audit](deadline_extraction_audit.csv), [Stage 3C metrics](../../../stage3c/v1.0.0/metrics.json), [generator](../../../stage3d/v1.0.0/generator.py), [extractor](../../../../benchmark/stage3b_pipeline.py#L34).
