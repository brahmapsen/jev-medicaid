# Six reproducible fictional API scenarios

Start a local server with both modes set to deterministic_mock as in QUICK_START. Use a disposable demo database or explicitly reset your known synthetic cases first; these commands change fictional case state. Never run resets/tests against a shared production project. `$ADMIN_API_KEY` must be exported in your shell; curl does not read `.env`. The key is never embedded in these examples.

```bash
export BASE_URL=http://127.0.0.1:8004
# Export your private local ADMIN_API_KEY yourself, without posting it in chat.
# Optional local-only reset to restore the canonical reference date/32 cases:
curl -s -X POST "$BASE_URL/api/v1/demo/reset" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"referenceDate":"2026-11-04"}'
```

For an automatic isolated run of all six, with a simulated reviewer for the exact known fictional policy:

```bash
export TEST_DATABASE_URL='postgresql+psycopg:///postgres?host=/tmp/cvrg-stage2-socket&port=55439'
uv run python -m scripts.demonstrate_stage4 --approve-demo-rule
```

That command creates/removes its own schema and never resets your ordinary demo database. [Captured results](../stage-4-scenarios.json). Mocks are labeled deterministic_mock; they are not AI results.

## 1. Renewal due in five days with missing income proof

```bash
curl -s "$BASE_URL/api/v1/cases/CASE-001"
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
```

With reference date 2026-11-04, deadline is 2026-11-09; priority High, flags include deadline_7_days and missing_documents. It is a workflow priority, not a probability of losing coverage.

## 2. Renewal due in 25 days with complete documentation

CASE-004 already has accepted documents and no pending follow-ups. Adjust only the explicit scenario deadline; the canonical seed retains its original frontend offset.

```bash
curl -s -X PATCH "$BASE_URL/api/v1/cases/CASE-004/facts" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"fictional":true,"renewalDueDate":"2026-11-29","note":"Configure the fictional 25-day example."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-004/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
```

Expected: Low priority, deadline_30_days, no missing_documents.

## 3. Beneficiary reports an income change

A message does not silently become a verified fact. The caseworker separately records the synthetic reported amount for rule evaluation.

```bash
curl -s -X POST "$BASE_URL/api/v1/beneficiary/CASE-002/messages" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"fictional":true,"actor":"Beneficiary","text":"My fictional monthly income changed to 2300 dollars."}'
curl -s -X PATCH "$BASE_URL/api/v1/cases/CASE-002/facts" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"fictional":true,"incomeCurrent":2300,"note":"Record synthetic reported income for caseworker verification."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-002/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
```

Expected: income_changed flag with the illustrative rule/version/source reference.

## 4. Uploaded evidence unrelated to the requested proof

Create three clearly fictional PDF files in /tmp:

```bash
uv run python - <<'PY'
from pathlib import Path
import pymupdf
for name,text in [
    ('cvrg-unrelated.pdf','FICTIONAL recipe for soup: 2 cups water and tomatoes.'),
    ('cvrg-income.pdf','FICTIONAL current pay stub: gross wages 1800 dollars.'),
    ('cvrg-household.pdf','FICTIONAL household roster: 2 family members.'),
]:
    doc=pymupdf.open(); page=doc.new_page(); page.insert_text((50,50),text)
    Path('/tmp',name).write_bytes(doc.tobytes()); doc.close()
PY
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/documents" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -F 'fictional=true' -F 'requirementId=CASE-001-DOC-1' \
  -F 'file=@/tmp/cvrg-unrelated.pdf;type=application/pdf'
curl -s -X POST "$BASE_URL/api/v1/documents/CASE-001-DOC-1/classify" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"fictional":true,"task":"evidence_sufficiency"}'
```

Expected in mock mode: Unrelated, humanReviewRequired=true, status=deterministic_mock. To exercise actual Jev, restart with JEV_MODE=live and a valid key; actual predictions may differ and remain preliminary. The uploaded document stays Submitted until human review. PNG/JPEG evidence is supported but OCR is not; empty extracted text yields not_evaluated.

## 5. Resolve documentation and recalculate priority

```bash
curl -s -X PATCH "$BASE_URL/api/v1/cases/CASE-001/documents/CASE-001-DOC-1/review" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"status":"Needs Correction","note":"Recipe does not address this fictional income request."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/documents" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -F 'fictional=true' -F 'requirementId=CASE-001-DOC-1' \
  -F 'file=@/tmp/cvrg-income.pdf;type=application/pdf'
curl -s -X PATCH "$BASE_URL/api/v1/cases/CASE-001/documents/CASE-001-DOC-1/review" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"status":"Accepted","note":"Caseworker reviewed the fictional income example."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/documents" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -F 'fictional=true' -F 'requirementId=CASE-001-DOC-2' \
  -F 'file=@/tmp/cvrg-household.pdf;type=application/pdf'
curl -s -X PATCH "$BASE_URL/api/v1/cases/CASE-001/documents/CASE-001-DOC-2/review" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"status":"Accepted","note":"Caseworker reviewed the fictional household example."}'
curl -s -X PATCH "$BASE_URL/api/v1/follow-ups/CASE-001-FOLLOW-1" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"status":"Completed","note":"Fictional documentation follow-up resolved."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
curl -s "$BASE_URL/api/v1/audit?caseId=CASE-001" -H "X-Admin-Key: $ADMIN_API_KEY"
```

Expected: High -> Medium, missing_documents removed, documents accepted, case In review. Priority remains Medium because the transparent baseline still considers a deadline within 14 days. Audit entries retain actor, request ID and before/after state; message/file content is not copied into audit payloads.

## 6. Fictional policy ingestion, review, approval and effect

```bash
curl -s -X POST "$BASE_URL/api/v1/policies/upload" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -F 'fictional=true' -F 'title=Fictional renewal workflow policy' \
  -F 'file=@app/data/sample_policies/fictional_renewal_policy.txt;type=text/plain'
curl -s "$BASE_URL/api/v1/rules?status=draft"
curl -s "$BASE_URL/api/v1/rules?status=needs_review"
# Before approval the new candidate must have no effect:
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
# Inspect the returned exact source, inclusive 0..10 condition and date first.
# Replace CAND-REPLACE with that valid draft ID; never approve the ambiguous candidate.
curl -s -X POST "$BASE_URL/api/v1/rules/CAND-REPLACE/approve" \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H 'Content-Type: application/json' \
  -d '{"version":1,"reviewer":"Demo caseworker","reviewNote":"Reviewed exact fictional passage, effective date and supported inclusive condition."}'
curl -s -X POST "$BASE_URL/api/v1/cases/CASE-001/assess" -H "X-Admin-Key: $ADMIN_API_KEY"
curl -s "$BASE_URL/api/v1/cases/CASE-001/assessments"
```

Expected: the approved rule adds enhanced_demo_follow_up and its recommended action. Historical assessments retain the rule versions/facts they used. The ambiguous candidate cannot activate. No official policy is downloaded and no eligibility decision is made.
