# Stage 3E-A deadline extraction root causes

## Provenance

The Stage 3D dataset and Stage 3B manifest hashes matched. The Stage 3B configuration inventory, source, rubric and catalog hashes verified. Saved prompt strings, settings and returned model identifiers matched the freeze. All 400 provider checkpoint hashes matched the saved pre-wrapper evidence. Recomputing routing from saved facts and model outputs reproduced all 400 records. This was local arithmetic and logic verification without new classification.

## Confirmed failures

1. **Unsupported date grammar.** The extractor supports a few ISO-date patterns for renewal, application and proof. “The current action date is …” and “be completed by …” are absent. This accounts for **56 of 64** genuine current-action-date misses. MD-LOGIC-0067 carries a December 5 renewal date and a separate January 3 proof extension. The extension pattern does not recover the earlier renewal date. [Date recognition](../../../../benchmark/stage3b_pipeline.py#L49)
2. **Task marker and keyword linkage.** The task parser expects “Pending action for the worker.” or certain sentence cues. The current-action-date group’s bare “Pending action:” yielded zero pending statuses, including **eight recognized reference dates**. MD-LOGIC-0033 has a recognized application extension but no pending task extracted. All 63 agency reference dates were recognized and pending status was present. **23** still failed linkage. In MD-LOGIC-0017, the date sentence refers explicitly to “this unfinished action”, while the separate action “Match the night-shift differential…” contains none of the renewal link keywords. [Task detection](../../../../benchmark/stage3b_pipeline.py#L34) · [Link filtering](../../../../benchmark/stage3b_pipeline.py#L63)
3. **Competing clocks.** In six by-date cases, the parser missed the renewal date and selected a valid but later proof extension. MD-LOGIC-0014 and MD-LOGIC-0191 got 49 days instead of three. The candidate set omitted the governing date. Calendar subtraction was correct for the selected date. [Candidate ranking](../../../../benchmark/stage3b_pipeline.py#L74)
4. **Review gap when recognition fails.** The unresolved-link flag requires a nonempty candidate list and becomes false if any candidate is accepted. Missing pending status routed all 67 current-action-date cases. A pending task with an unrecognized date can escape deadline-specific review. A valid later proof date can also mask the missing renewal clock. The policy projector runs separately and did not reject any deadline. [Review routing](../../../../benchmark/stage3b_pipeline.py#L142) · [Policy projection](../../../../benchmark/stage3b_pipeline.py#L110)

The three current-action-date rows without a genuine clock are two completed corrections with separate filing (MD-LOGIC-0073 and MD-LOGIC-0147) and one application with missing signed receipt (MD-LOGIC-0089). The CSV uses one primary category per case. The task marker also failed in the 56 rows primarily counted as date-pattern misses.

## P1 errors and the safety gate

All **23 Jev** misses (12 P2, 11 P3) and all **10 GPT-4o-mini** misses (all P2) were U1 reference cases. None had the correct urgent deadline in its extracted facts. For Jev, 15 reference dates were unrecognized, five were recognized but unlinked despite pending status, and three were recognized but pending status was missing. For GPT-4o-mini, all ten reference dates were unrecognized and two had a later date incorrectly selected. Neither model missed a P1 reference driven by the coverage-gap or blocked-care criteria U2/U3.

The audit confirms an absent or wrong structured urgency signal at every P1 miss. Its effect on raw choices is unproven because the models still saw the narratives. For MD-LOGIC-0014 the LLM rationale names the three-day renewal interval while returning P2. In MD-LOGIC-0031 it emphasizes the childcare barrier, which may have displaced the deadline in its reasoning. No missing coverage-interruption statement or policy mismatch was identified as the cause of these U1 extraction gaps.

The safety override requires a raw P2/P3 and a supported interval of at most seven days. **16** cases met the interval condition and both providers already called all 16 P1. The safety gate therefore made **zero overrides** as designed. It received no correct qualifying interval on any missed P1. All 23 Jev misses were sent for review. Eight LLM misses were sent for review and two were accepted at P2.

Sources [all deadlines](deadline_extraction_audit.csv), [P1 misses and rationales](p1_error_analysis.csv), [override code](../../../../benchmark/stage3b_pipeline.py#L155), [saved execution inputs](../../../stage3d/v1.0.0/execution_inputs.json).
