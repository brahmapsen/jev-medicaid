# Risks and assumptions

| Risk or assumption | Evidence or open question | Acceptance gate |
|---|---|---|
| Unverified workflow fit | Software has mocked care-worker and beneficiary screens. CHW intake, ownership and escalation practices remain assumptions. | Discovery with navigators or CHWs using fictional material before product claims. |
| Incorrect dates or interpretations | Existing deadline and P2/P3 diagnostics supply known regression classes. [Stage 3E](../../../../benchmark/stage3e) · [Stage 3F](../../../../benchmark/stage3f) | Test conflicting, missing and future-effective facts, expose citations, and require human review when critical. |
| Unresolved work reporting | The frozen catalog and questions retain uncertainty. [Stage 1E freeze](../../../../benchmark/stage1e/v1.0.0/frozen) | Refer unresolved scenarios to review. Require documented verification before applying new case-level consequences. |
| Conflated priority systems | The runtime and benchmark use different schemas and responsibilities. [Case assessment](../../../../app/services/case_assessment.py) · [Priority classifier](../../../../app/services/priority_classifier.py) | Version the new adapter and audit label provenance, disagreement and routing under the new contract. |
| Cross-visitor data access | Existing demo reads and key-based mutations lack visitor ownership. [Cases](../../../../app/api/cases.py) · [Security](../../../../app/core/security.py) | Prove isolation for reads, events, commands, resumes and reset, and gate legacy public routes. |
| Duplicated effects or orphaned runs | Existing graphs have no persisted resume design. [Case graph](../../../../app/workflows/case_graph.py) | Demonstrate idempotency and reconciliation across injected failures at commit boundaries. |
| Abuse, cost or sensitive inputs | A public endpoint may attract traffic or inappropriate submissions. | Fixture-only input, bounded retention/budgets and verified recovery from throttling. |
| Deployment reachability and provenance | Backend Git metadata was unavailable and no cloud runtime was accessed. | Confirm canonical backend checkout, Supabase TLS/pooling, staging readiness and release provenance before public deployment. |
| Premature scope expansion | Policy navigation, exemption screening, provider documentation and work-requirement workflows have different owners and consequences. | Treat them as future proposals after evidence of demand. Keep current work scoped to renewal rescue. |
