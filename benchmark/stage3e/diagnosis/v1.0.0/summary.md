# Stage 3E-A diagnostic summary

**191 of 200** cases had a genuine operative deadline. Exact-date recall was **0/64** for current-action-date wording, **40/63 (63.5%)** for agency-notice wording and **5/64 (7.8%)** for completed-by-date wording. Six by-date cases extracted a real but later proof date instead of the governing renewal deadline.

The current-action-date format had 56 unrecognized reference dates and eight recognized dates without an extracted pending task. Three cases had no genuine operative date. As implemented, the policy helper does not make the clock-linking decision.

All **23 Jev** and **10 GPT-4o-mini** P1 misses lacked the correct extracted urgent date. Every miss was deadline-based. The association is confirmed. The effect on the raw model choice is unresolved because the narratives still contained relevant dates, and at least one LLM rationale explicitly identified the three-day interval while giving P2.

The override operated as written. The only 16 cases with a supported extracted urgent interval already had raw P1 from both models. No missed P1 supplied a qualifying interval to the safety check.

The three priorities are recognizing supported date variants, linking dates to explicitly pending tasks, and keeping separate clocks and unresolved deadline evidence in the selection and review logic. See [proposed tests](proposed_unit_tests.md) and [fixes for review](recommended_fixes.md).
