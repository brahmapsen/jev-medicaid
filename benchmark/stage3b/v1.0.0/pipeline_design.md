# Stage 3B pipeline design

The input boundary is the Stage 1E narrative projection. The assessment date comes from corresponding public case metadata. Preprocessing receives only those two fields and the frozen catalog. It completes before joining annotations, which are used only for local splitting and scoring. No reference label, private structured case record, generator rationale, expected priority or scenario tag enters provider evidence.

## Extraction

The shared Python extractor uses conservative patterns for explicit task, workflow and evidence wording. Each fact retains its source span, status and uncertainty. Recognized direct dates, confirmed extensions, older proof closures and contact dates are handled separately. A deadline requires a pending task, a typed date and a supported task link. For application targets the narrative must also establish a signed application. Multiple unreconciled dates of the same clock kind are treated as unresolved. Days remaining use calendar date subtraction. Narrative task links that the extractor cannot support remain unknown. The extraction is designed for this synthetic narrative format and can miss valid free-text dates or semantic links. The [fact audit](fact_extraction_audit.csv) makes these limitations inspectable.

## Classification and routing

Both providers receive the same canonical evidence. Their instructions give U1/U2/U3 precedence, require an evidence-backed criterion and ask for a specific review reason or `none`. Jev returns separate native Choice answers. Its rationale is the selected criterion description with an extracted evidence span where available. Its missing-information list comes from the shared extractor. GPT-4o-mini returns a single strict JSON response with a generated rationale and missing-information list. The report retains the requested and returned model IDs.

The raw priority remains the model choice. The safety check raises a raw P2 or P3 to P1 only for a supported operative deadline within seven calendar days or overdue. It records U1 and the extracted evidence. Overrides always refer for human review. A missing raw priority remains unclassified. Review also covers an affirmative model reason, priority confidence below 0.85, missing or ambiguous operative evidence, tied Jev priority probabilities and inconsistency between model priority and supporting criterion. The pipeline preserves the separate Jev review confidence without treating it as a second automatic gate. Neither model confidence is calibrated.

Sources [extractor and safety routing](../../../benchmark/stage3b_pipeline.py), [request construction](../../../scripts/run_stage3b.py), [frozen configuration](frozen_manifest.json).

## Observed extraction coverage

The extractor supported an operative date in 153 cases, including 43 with seven or fewer days remaining. Both providers already chose P1 on those 43 cases, so the safety check made zero live overrides. The other 147 cases had a recognized date without a supported task link under this conservative extractor. This distinguishes the extractor's evidence threshold from the structured generator's reference facts. It does not establish that those 147 dates are unusable by a person reading the narratives.
