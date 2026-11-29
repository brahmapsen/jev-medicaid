# Frozen operational decisions

Rubric 0.1.0 orders P1_URGENT above P2_PRIORITY above P3_ROUTINE. Apply the full frozen rubric to administrative caseworker priority as of 2026-11-15. Special review is an independent decision. The Maryland policy catalog is frozen at 0.1.0, with individual rule versions recorded in the catalog.

Both benchmark classifiers use an experimental, unvalidated confidence threshold of 0.85. The comparison is strictly below the threshold.

- Jev abstains if priority confidence is below 0.85 or multiple priority probabilities tie with the selected probability under Python `math.isclose` (absolute tolerance 1e-9, default relative tolerance). It also withholds accepted priority and routes to review when its separate review answer is `review_required` or has confidence below 0.85. The latter two conditions alone leave status as `predicted`. The service validates both confidence values, class labels and probability distributions before routing.
- The LLM abstains if its self-reported confidence is below 0.85. It also withholds accepted priority if it predicts special review, even when status remains `predicted`. Its self-report is uncalibrated.
- Provider or response validation errors have status `error`, no accepted priority, abstention and human review. The source hashes in configuration.json identify the exact implementation.

The prompt text files preserve the full strings, including trailing whitespace. Jev sends two Choice questions with the criteria in configuration.json. The LLM sends the frozen system message, then serializes only the narrative and assessment date into the human message and requests the frozen structured decision. The requested LLM model name is the current configured alias. A future execution must record model identifiers returned by the providers.
