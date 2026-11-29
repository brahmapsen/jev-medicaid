# Frozen Stage 1E routing rules

Apply rubric 0.2.0 as of each case’s assessment date. Use the exact provider prompts and request schema in the selected arm configuration. Record the model identifiers returned by the providers if a future execution is approved.

Both benchmark classifiers use an experimental, unvalidated confidence threshold of 0.85. The comparison is strictly below the threshold.

- Jev abstains if priority confidence is below 0.85 or multiple priority probabilities tie with the selected probability under Python `math.isclose` (absolute tolerance 1e-9, default relative tolerance). It also withholds accepted priority and routes to review when its separate review answer is `review_required` or has confidence below 0.85. The latter two conditions alone leave status as `predicted`. The service validates both confidence values, class labels and probability distributions before routing.
- The LLM abstains if its self-reported confidence is below 0.85. It also withholds accepted priority if it predicts special review, even when status remains `predicted`. Its self-report is uncalibrated.
- Provider or response validation errors have status `error`, no accepted priority, abstention and human review. The release manifest pins the classifier source for routing.
