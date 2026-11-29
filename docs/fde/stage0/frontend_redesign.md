# Frontend redesign

Use one Renewal Rescue screen for community health workers and enrollment navigators. Start with a readable fictional notice and an assessment date. On completion of each step, show extracted facts alongside notice excerpts and effective-dated policy sources. Give the recommendation, missing-document checklist and draft outreach their own review section. Show changes after a sample document is received and the case is reassessed.

| Surface | Behavior |
|---|---|
| Start | Choose a sample notice, preview it, start an owned run, and show clear progress and recovery states. |
| Review | Display date evidence, policy title/source/effective date, unknowns, Jev recommendation and explanation. Allow approve, request revision or escalate. Bind approval to the visible plan revision. |
| Follow-up | Render outstanding and completed tasks, offer allowlisted sample receipts, and show which tasks or facts changed. |
| Timeline | Reuse event layout for durable state changes, review pauses and retry outcomes. Provide timestamps, accessible status announcements and keyboard navigation. |

Reuse `cvrgweb/src/components/ui/primitives.tsx`, `layout/brand.tsx`, `cases/activity-timeline.tsx` and workflow patterns. Replace the mock client at this boundary with a narrow typed adapter and Zod response validation. Existing portal routes can remain outside the public demo or retire separately. Use an allowlisted sample selector in place of public upload.

Proposed API surface under `/api/v1/renewal-rescue` includes session creation, fixture metadata, run creation, run state, cursor-based event reads, revision-bound approval and receipt commands, and session reset. Browser calls a same-origin Next server route holding the session cookie. It forwards only the scoped token and approved fields. Use status polling with backoff for the first version, plus cancellation on page exit. Rehydrate from the server after refresh. Reserve push updates for measured need.
