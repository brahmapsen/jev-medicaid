# Stage 3 live verification — November 5, 2026

**Current result: passed.** Both Jev and OpenAI were verified independently and in the combined LangGraph workflows with actual provider calls using fictional data only. Previous authentication failures were resolved by the user's updated credential.

## Verified results

- Jev: document classification -> Proof of income; follow-up -> Request missing documents; preliminary evidence assessment -> Unrelated, requiring human review. Returned model IDs, confidence, probabilities and timestamps were preserved.
- OpenAI structured extraction: one supported draft and one ambiguous needs_review candidate from the fictional sample. Both date bounds (>=0 and <=10 days) were validated before the supported candidate could activate.
- OpenAI explanation planning: verified rule/fact citations returned successfully; plain-language templates were rendered exclusively from deterministic matches and facts.
- Independent case graph: all five requested nodes executed and assessment history was verified.
- Combined policy/case graph: draft candidates initially had no effect. Explicit scripted review of the exact known fictional sample in a disposable schema activated enhanced_demo_follow_up; subsequent deterministic evaluation matched that flag. The ambiguous candidate remained unapproved. Historical assessment flags were preserved.
- Jev classified a fictional recipe as unrelated to income verification; human review was required without accepting the document or changing deterministic priority.

## Validation fix discovered during live testing

The first successful OpenAI extraction returned only days_until <=10 for an inclusive upcoming window, which would also match overdue cases. The existing scripted approval guard refused that non-exact sample. Source validation now additionally holds this mismatch as needs_review, and the structured prompt provides an explicit two-bound example. A regression test covers the omitted lower bound. The final live extraction returned both correct bounds and passed the unchanged exact-sample approval restriction.

**Automated regression result: 100 passed in 11.77s.** Automated provider calls remain mocked; the separate live demonstration actually called both providers.

## Scope and artifacts

[Full live responses](stage-3-live-responses.json) and [independent OpenAI extraction](stage-3-policy-live.json). Demonstrations used newly created temporary schemas in the isolated local PostgreSQL instance and removed them afterward. No Supabase, bps_database, risk or frontend changes occurred. No official state/federal policy was accessed. These few fictional scenarios verify integration, not production model accuracy. No additional API server was started.

Reproduce:

```bash
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run python -m scripts.demonstrate_stage3 --component all --live --approve-demo-rule
uv run pytest -q
```

Provider keys were neither printed nor stored in response artifacts. Stage 4 remains pending explicit approval.
