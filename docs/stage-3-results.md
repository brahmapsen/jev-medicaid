# Stage 3 review report

**Update November 5, 2026:** Subsequent live verification passed for both providers and combined workflows. Regression suite is now 100 passing tests after a date-window validation fix. See [live results](stage-3-live-results.md). The mocked-review results below are historical.

Stage 3 is implemented and stops for review before Stage 4. All source changes are in `/home/bsen/hlth/cipprojs/cvrg`. Neither `risk` nor `cvrgweb` was modified. Supabase and `bps_database` were not accessed or changed.

The user selected **mocked demonstrations for this review** after being informed that provider keys were absent. Real adapters and their installed interfaces are implemented and tested; live provider account/model compatibility and real model accuracy are **not verified**. No paid API calls were made and no mock is represented as an AI prediction.

## Implemented

- Verified and installed typesafe-sdk 0.7.5, LangGraph 1.2.19, langchain-openai 1.7.4, OpenAI SDK 3.45.0 and PyMuPDF 1.28.2. Exact public SDK signatures, result fields and retry configuration are captured in [stage-3-sdk-verification.json](stage-3-sdk-verification.json). TypeSafe uses Choice + system_one, not an invented SDK API.
- Typed Jev results for document type, operational follow-up and preliminary evidence sufficiency. Actual model/confidence/probabilities/timestamps are retained when valid; configurable confidence routing and explicit not_evaluated/disabled/failure states. The installed SDK rejects null Choice confidence, which correctly becomes not_evaluated. Explicit deterministic mocks claim no confidence or actual AI provenance.
- Synchronous LangGraph case workflow with exact requested five nodes, persisted intermediate snapshots, separate AI operational suggestions, and a save-time guard against overwriting deterministic facts/results/priority/actions.
- Grounded explanation planning through LangChain/OpenAI structured output. Models may select only verified matched-rule IDs and evidence keys; application templates render source-backed plain language. Invalid references/refusals/provider errors fall back to deterministic explanations. Free-form model claims are never accepted as grounded explanations.
- Synchronous LangGraph policy workflow with page-preserving text/PDF extraction, bounded sections, structured OpenAI candidate proposals, Pydantic/declarative validation, exact source/date checks, unquoted-threshold detection and a human review queue. Original bytes, pages, extraction provenance and intermediate state persist.
- Explicit admin-protected upload, approval, rejection and version endpoints. Only the latest validated draft can activate; ambiguous/unsupported candidates cannot bypass review. Replacement approval supersedes the prior version atomically and audits the decision. Historical assessments retain old versions. Future scheduled activation is refused rather than superseding a valid current rule early.
- A clearly fictional policy with one supported ten-day follow-up candidate and one ambiguous information request. Mocks are sample-only and do not fabricate candidates for arbitrary text.
- Standalone bounded classification endpoint and submitted-document classification using explicitly fictional descriptions. Classifications persist without changing document acceptance or deterministic priority. Actual case file upload/review remains Stage 4 work.
- Migration 002 adds policy metadata to the existing six-table schema; no extra application table, database service, broker, worker or vector store was added. Existing Stage 2 assessments remain readable with defaults for new fields.

## Endpoint additions and changes

New paths:

- POST /api/v1/classifications
- POST /api/v1/documents/{document_id}/classify
- POST /api/v1/policies/upload
- GET /api/v1/policies
- GET /api/v1/policies/{policy_id}
- GET /api/v1/rules
- GET /api/v1/rules/{rule_id}
- POST /api/v1/rules/{rule_id}/approve
- POST /api/v1/rules/{rule_id}/reject
- POST /api/v1/rules/{rule_id}/versions

Existing POST /cases/{case_id}/assess now executes the case LangGraph; /health reports stage 3. Live-mode assessments and all paid/mutating AI review endpoints require X-Admin-Key. Read-only case/dashboard/worklist/rule evaluation routes never invoke providers. /docs and /openapi.json expose 23 endpoint paths.

## Test results

```bash
cd /home/bsen/hlth/cipprojs/cvrg
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run pytest -q
```

**99 passed in 10.19s, no warnings.** Integration tests use generated local PostgreSQL schemas and clear ambient provider configuration; they do not load real keys or make paid calls. All Stage 2 regression tests remain included.

New coverage: real SDK HTTP parsing and request construction; confidence/label/probability validation; 401/429/503 and connection failure handling; disabled/missing-key/mock provenance; PDF page preservation and file/size/page/text limits; unsupported operators and unquoted thresholds; structured LangChain invocation and invalid/refused output; source citation validation; both graph traces/intermediate snapshots; provider failure fallback; malicious priority-override rejection; grounded explanation/fallback; policy persistence; explicit approval/rejection/versioning; future activation refusal; historical snapshots; document unrelated routing; and protected endpoint behavior. Installing the TypeSafe SDK's httpx2 dependency also removed the previous Starlette TestClient warning.

## Independent demonstrations, then integration

```bash
uv run python -m scripts.inspect_ai_sdks
uv run python -m scripts.demonstrate_stage3 --component jev
uv run python -m scripts.demonstrate_stage3 --component policy
uv run python -m scripts.demonstrate_stage3 --component case
uv run python -m scripts.demonstrate_stage3 --component all --approve-demo-rule
```

The first two components run without a DB. Case/all require the isolated TEST_DATABASE_URL exported above. Each DB demonstration creates/removes its own temporary schema. `--approve-demo-rule` explicitly simulates a reviewer only for the exact known fictional sample after checking its passage/date/flag/condition; it is not a real human policy approval. Ordinary API use requires a human to review and call approval explicitly.

Verified mock results:

- Independent Jev: Proof of income; Request missing documents; Unrelated. All are labeled deterministic_mock, null confidence/probabilities, human review required.
- Independent policy: one draft candidate with a grounded inclusive 0..10 day condition; one needs_review candidate with no invented deadline/type/date.
- Independent case graph: all five requested nodes executed, structured intermediate state persisted, assessment retrievable; policy ingestion was not invoked.
- Combined graph/API flow: draft policy initially had no effect. Explicit simulated approval added enhanced_demo_follow_up to CASE-001's deterministic matched flags and recommended actions. Workflow priority remained independently calculated. Historical assessment flags stayed unchanged.
- Unrelated fictional recipe supplied for income verification produced Unrelated and a human-review suggestion; document status remained Submitted and no eligibility decision was made.

Artifacts: [Jev](stage-3-jev-mock.json), [policy](stage-3-policy-mock.json), [independent case + combined flow](stage-3-integrated-mock.json), [localhost HTTP responses](stage-3-http-mock.json). These establish wiring/deterministic behavior, not live model performance.

## Local HTTP verification and current server state

The Stage 3 metadata migration was applied only to the isolated local coveragesignal_demo database after checking its name and private Unix-socket path. A temporary server on 127.0.0.1:8003 successfully served health, status, OpenAPI, standalone classification, policy upload, document classification, case assessment and assessment history. A fictional policy was left as draft/needs_review for manual review, and fictional assessment/evidence examples were persisted there. No rule was approved in the ordinary demo schema; scripted approvals occurred only in disposable demonstration schemas.

The Stage 3 verification server was **stopped cleanly after checks**. Start it in your own terminal:

```bash
JEV_MODE=deterministic_mock OPENAI_MODE=deterministic_mock \
  uv run uvicorn app.main:app --host 127.0.0.1 --port 8003
```

Open http://127.0.0.1:8003/docs. The earlier Stage 2 process on 8001 may still exist; this stage did not stop an unrelated/user process. No new background API process remains from Stage 3 verification.

## Live verification later

Save valid TYPESAFE_API_KEY and OPENAI_API_KEY only in private .env. Keys alone never activate requests; select live mode explicitly. The demo script accepts --live and refuses missing required keys. For example:

```bash
uv run python -m scripts.demonstrate_stage3 --component jev --live
uv run python -m scripts.demonstrate_stage3 --component policy --live
uv run python -m scripts.demonstrate_stage3 --component all --live --approve-demo-rule
```

Actual provider errors remain explicit and do not fall back silently to mocks. No production accuracy claim or real-key verification is made by this report.

## Known limitations and next stage

- Live provider compatibility, billing/account access, model output quality and evaluation accuracy remain pending, as requested for this mocked review.
- No real policy/beneficiary data, production authentication, verified reviewer identities or actual eligibility decisions. Demo confirmation is not a PII detector.
- No case file upload/review API, task/case/portal mutations, small labeled Jev evaluation dataset, OCR, scheduled future rule promotion or comprehensive mutation audit coverage yet. Those remain Stage 4 work. Default classifiers do not infer document contents from filenames/metadata alone.
- Policy source checks enforce literal citations, supported grammar and numeric/date grounding, not complete semantic equivalence; human approval remains mandatory. Explanations are intentionally templated from verified facts rather than unconstrained model prose.
- Synchronous extraction has bounded sections and per-operation timeouts; long/malformed documents need further processing isolation before production. Read projections remain optimized for 32 records rather than high-volume traffic.
- Supabase/Render remain undeployed, and the frontend still uses its local mock. No existing RiskSignal database objects were changed.

After explicit Stage 4 approval: implement remaining endpoints, complete audit logging, comprehensive endpoint tests and the small synthetic Jev evaluation dataset, remaining scenario documentation and Render deployment configuration. Stop here for review.

## Files created

- `app/schemas/classification.py`
- `app/schemas/policies.py`
- `app/services/explanations.py`
- `app/services/policy_review.py`
- `app/data/sample_policies/fictional_renewal_policy.txt`
- `db/migrations/002_policy_workflow_metadata.sql`
- `scripts/inspect_ai_sdks.py`
- `scripts/demonstrate_stage3.py`
- `tests/test_jev.py`
- `tests/test_policy_extractor.py`
- `tests/test_stage3.py`
- `docs/stage-3-sdk-verification.json`
- `docs/stage-3-jev-mock.json`
- `docs/stage-3-policy-mock.json`
- `docs/stage-3-integrated-mock.json`
- `docs/stage-3-http-mock.json`
- `docs/stage-3-results.md`

## Files modified

- `app/core/config.py`
- `app/db/models.py`
- `app/schemas/rules.py`
- `app/schemas/system.py`
- `app/services/jev_classifier.py`
- `app/services/policy_extractor.py`
- `app/services/case_assessment.py`
- `app/services/rules_engine.py`
- `app/workflows/case_graph.py`
- `app/workflows/policy_graph.py`
- `app/api/cases.py`
- `app/api/documents.py`
- `app/api/policies.py`
- `app/api/rules.py`
- `app/api/system.py`
- `app/main.py`
- `tests/conftest.py`
- `tests/test_scaffold.py`
- `pyproject.toml`
- `uv.lock`
- `.env.example`
- `README.md`
- `docs/api-contracts.md`
- `docs/architecture.md`

Private .env was read only to detect key presence and use the existing local DB/admin configuration; this stage did not write or print provider keys. Temporary scripts/logs were confined to task-specific /tmp files.

## Primary integration references

- [TypeSafe Python SDK](https://docs.typesafe.ai/sdk/python), plus installed source/signature inspection.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api).
- [LangChain ChatOpenAI structured output](https://docs.langchain.com/oss/python/integrations/chat/openai).
- [Official OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
