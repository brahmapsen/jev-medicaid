# Root causes of Jev P2 to P3 disagreements

The primary diagnosis is **MODEL_DECISION_ERROR in 17 of 17 cases on the stated facts**, with **EXTRACTION_FAILURE as a secondary factor in all 17**. The full saved input includes the decisive sentence in all cases. The missing structured evidence is confirmed. Whether that gap caused a raw priority choice cannot be isolated from one response. Four decisions have moderate diagnostic confidence because their underlying T4 reference could benefit from adjudication. The other 13 have stronger narrative support.

| Pattern | Exact count | Interpretation |
| --- | ---: | --- |
| T4 required record correction | 8 of 8 T4 references | All eight were assigned P3/R1. The structured change field was empty in all eight. The pending required correction remained explicit in the narrative. |
| T2 material conflict | 9 of 16 T2 references | All nine chose P3/R1 alongside a separate conflicting-evidence review answer. The structured conflict field was empty. The barrier field and narrative still recorded the blocker. |
| T1 deadline or T3 completion/access barrier | 0 of 26 T1 and 0 of 16 T3 references | Neither criterion contributed a P2→P3 downgrade. |
| Task status or operative deadline extracted incorrectly | 0 of 17 | Every case had pending status and December 23, 38 days after assessment. Eight T4 cases illustrate the distinction between receiving a report and closing a correction. Jev did not explicitly say that any task was complete. |
| Explicit work-policy applicability context | 3 of 17 | The identity-document cases retained a before-effective-date status for future work reporting. No case-level applicability error was confirmed. |
| Missing change-reporting rule context | 8 of 17 | All eight T4 payloads omitted MD-R04. The policy topic matcher looks for “required update” or “change report”, while these narratives use “reported update” and “required correction”. The narrative still supports an operational T4 assessment on the stipulated facts. |
| Questionable reference, pending adjudication | 4 of 17 | The unit-number narratives assert a required correction, but the action says to confirm the number. Human adjudication should decide whether this is a required record correction affecting renewal or ordinary correspondence follow-up. No reference label was shown to be definitively wrong. |

**Family concentration.** Unit-number mail return contributed 4/4 P2 references, night-shift differential 4/4, dependent support declaration 4/4, military-service document intake 3/4 and the pharmacy insurer bridge 2/4. These five families account for all 17 misses. The wording distribution was seven completed-by, five agency-notice and five current-action-date. Each wording bucket contained 22 P2 references. The templated cases are related observations.

**Routing.** Twelve went to review. Nine had both low confidence and conflicting evidence, and three had low confidence only. Five were accepted as P3 against their provisional P2 references. Four were the questionable unit-number references and one was MD-LOGIC-0043, an explicit wage-period correction with confidence exactly 0.85. The rule uses a strict less-than comparison. The router reproduced all 17 recorded decisions. It did not have a separate guard for a contradiction between R1 and material facts when the priority and criterion agreed. No urgency override applied to the 38-day clocks.

**Provenance and rationale limits.** The saved pre-wrapper case input is available. Each audited payload hash matches the freeze and Jev’s checkpoint. Wire bodies or a provider-side echo were unavailable. The raw provider response chose R1 in all 17. The stored rationale is the runner’s criterion description plus an extracted evidence span where available. It cannot establish why Jev internally chose P3.

Sources [case-level evidence](case_analysis.csv), [routing audit](routing_audit.csv), [case-level analysis](case_analysis.md), [rubric T2/T4/R1](../../../stage1e/v1.0.0/frozen/rubric.md#L30), [Jev response and rationale construction](../../../../scripts/run_stage3b.py#L79), [fact extraction and routing](../../../../benchmark/stage3b_pipeline.py#L101).
