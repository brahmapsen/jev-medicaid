# Proposed wording regression tests

These are specifications for a later implementation stage. They identify existing case anchors and proposed local text substitutions. No cases were generated or evaluated for these tests. Use November 15, 2026 as the observation date. Each test should assert source span, task state, task link, operative date, days remaining, and review or override behavior where relevant.

| Existing case | Proposed wording pair or negative control | Expected extraction and reason |
| --- | --- | --- |
| MD-LOGIC-0005 | “The renewal response is due November 18” / “The current action date for this unfinished renewal response is November 18, 2026.” Retain the notice source and task. | Pending. Operative November 18, +3 days. Both phrases state the same notice-backed obligation. |
| MD-LOGIC-0033 | Preserve the signed application and extension, and switch “Pending action:” to “Pending action for the worker.” | Pending. Extension date December 21, +36 days. The new date replaces the old date for the same processing task. |
| MD-LOGIC-0017 | Retain verbatim “for this unfinished action”, or say explicitly that the wage-record task must finish by the renewal date. | Pending. December 23, +38 days. The referential link governs without requiring the word “renewal” in the action name. |
| MD-LOGIC-0067 | “The current action date is December 5 for the unfinished renewal response” / “The renewal response must be completed by December 5.” Keep the separate proof extension. | December 5, +20 days. Keep January 3 as a later proof date. It does not supersede renewal. |
| MD-LOGIC-0014 | Compare “be completed by November 18” with “the renewal response is due November 18”. Keep the January 3 proof extension. | Operative November 18, +3 days. If raw choice is P2/P3, apply U1 override and require review. |
| MD-LOGIC-0022 | Provide the signed application date as background and retain the explicitly recorded decision target. Negative control removes the target sentence. | With both, select November 18, +3 days. With receipt alone, retain intake evidence and leave the benchmark clock unresolved. |
| MD-LOGIC-0019 | Retain the December 23 renewal clock and separately label December 1 as the prescribed refill date. Also test “future appointment on December 1” alone as a negative clock cue. | Renewal deadline December 23, +38 days. Refill or appointment date is access evidence. Neither is a U1 processing deadline. |
| MD-LOGIC-0073 | Add a document filing date to the already completed wage correction. Contrast “file the completed slip” with an explicit, still-open notice-backed correction task. | A completed correction date supplies no operative clock. A distinct unfinished notice-backed task can supply one. |
| MD-LOGIC-0147 | Compare “the notice was issued on September 20” with “the case log was updated on September 20” in the completed-correction context. | Preserve the respective evidence type. Neither date establishes a deadline for the pending filing task. |
| MD-LOGIC-0089 | Keep missing signed receipt and add an unrelated contact date as background. | Pending with unknown operative deadline. Route for the unresolved receipt or clock without inventing dates. |
| MD-LOGIC-0037 | Retain the superseded November 17 proof date, then paraphrase it as “historical proof response deadline before approval of the January 3 extension.” | Historical proof date stays superseded. The December 5 renewal date remains operative, +20 days. |
| MD-LOGIC-0046 | Rephrase the recorded November 18 decision target as the agency’s operative processing due date and preserve signed receipt. Contrast with an advisory follow-up date. | In the first two versions, November 18, +3 days. Leave the advisory date outside deadline evaluation. |

For an additional boundary assertion within the first test, move the confirmed date to November 22 and then November 23. Seven days can trigger the override for a lower raw choice. Eight days cannot.

Sources [existing case narratives and clock evidence](deadline_extraction_audit.csv), [frozen rubric](../../../stage1e/v1.0.0/frozen/rubric.md).
