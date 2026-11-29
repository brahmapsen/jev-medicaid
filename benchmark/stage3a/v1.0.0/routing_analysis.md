# Confidence and human-review routing

The saved provider responses explicitly requested special review on **300 of 300 cases for each model**. Every request therefore routed to human review and none received an accepted priority. The threshold adds reasons for some rows. It cannot explain universal deferral.

| Reason or outcome | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Affirmative special review | 300 | 300 |
| Priority confidence below 0.85 | 201 | 205 |
| Jev review confidence below 0.85 | 118 | N/A |
| Tied Jev priority probabilities | 0 | N/A |
| Errors or malformed responses that triggered review | 0 | 0 |
| Special-review prediction was the sole recorded reason | 94 | 95 |
| Priority confidence at or above 0.85 | 99 | 95 |
| Priority confidence exactly 0.85 | 4 | 12 |
| Accepted priority | 0 | 0 |

Reasons can overlap. Jev’s combinations were affirmative review alone 94, review plus low priority confidence 88, review plus low review confidence 5, and all three 113. The LLM had affirmative review alone 95 and affirmative review plus low confidence 205.

The audit decoded the original Jev Choice responses and GPT-4o-mini JSON. Locally recomputed flags, abstention and acceptance matched all 600 results. Both use a strict `< 0.85` comparison, so exactly 0.85 clears the low-confidence gate. Jev returns a separate confidence field and per-choice probabilities. Its returned confidence differed from the selected class probability on all 300 cases. The LLM reports its own confidence in the response JSON. Neither confidence is calibrated here, and the numerical scales should be compared with care.

## What triggered the review decision itself?

The implementation has no separate policy-uncertainty auto-route. Directions in the prompt ask for independent special review, including uncertainty where appropriate. Missing required model output and provider errors did not occur. The artifacts contain no evidence that a safety filter forced routing. They contain no per-case special-review reason from either provider. Jev’s extra Choice and the LLM rationale concern **priority**, so neither establishes which review criterion the model intended to invoke.

The generator flagged 153 cases for special review. Each model also flagged every one of the other 147. MD-PUB-0003 is a routine example with an explicit ordinary task, confirmed active coverage and no generated special-review flag. MD-PUB-0045 has a separately documented proof extension and a live six-day renewal clock, and the generator supplies no special-review flag. The constant affirmative output across these and the work-policy cases is a confirmed model-output pattern. An overly broad interpretation of special review, prompt priming or answer framing remain hypotheses. No application-side routing arithmetic defect was detected.

Sources [routing code and response parsing](../../../scripts/run_stage2_benchmark.py#L96), [final acceptance](../../../scripts/run_stage2_benchmark.py#L169), [frozen routing rules](../../stage1e/v1.0.0/frozen/decision_rules.md), [raw Jev](../../stage2/v1.0.0/raw_jev.jsonl), [raw LLM](../../stage2/v1.0.0/raw_llm.jsonl), [reference annotations](../../stage1e/v1.0.0/annotations.jsonl).
