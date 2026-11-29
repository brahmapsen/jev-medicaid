# Stage 1D development package v0.2.0

This release contains 30 authored, multi-factor synthetic development cases. Their priorities and special-review reasons are provisional. [Stage 1D audit](../../../docs/priority-stage1d-audit.md)

## Rubric amendments and legacy examples

The versioned [rubric 0.2.0](rubric.md) preserves P1_URGENT, P2_PRIORITY, P3_ROUTINE and the existing priority bands. [Rubric 0.1.0](../../../rubric.md) and the [15 legacy examples](../../../policy/priority_examples.json) retain their original text, labels and review codes. The impact below is a reading of the original facts under the clarified wording.

| Amendment | Effect on the original examples |
| --- | --- |
| Competing deadlines | The known task clocks in 001, 003, 004, 006, 007, 009, 010, 011, 013 and 014 stay in their recorded bands. The unknown application clock in 008 remains a review issue. In 015 the supported extension replaces the old clock. The access and reconsideration facts in 002 and 005 still support their existing urgent priorities. |
| Completion barriers and change correction | 009 retains T3 because the contact and proof barriers remain unresolved. 010 retains T4 because the reported marriage still requires record correction. The ordinary available evidence or completed verification in 011–014 supplies no completion-barrier trigger. Childcare and caregiving are exercised in the new cases. |
| Reporting applicability | The ordinary change in 010 retains T4. The completed ex parte renewal in 012 retains routine service follow-up, and 015 retains R1 with a future-policy review flag. None of the 15 legacy narratives supplies an operative work-reporting clock. |

## Policy checks

The deterministic checks consume source-linked catalog rules and structured facts. They distinguish historical references, dated rule scope, unknown facts, and rules outside the evidence window. The baseline catalog has a single verified observation date for current policy. Its undated entries remain historical references on that date. For prospective cases the fixtures can supply a confirmed ordinary renewal or application date as an agency-recorded fact. This does not extend the effective range of the underlying catalog. A recorded clock must be linked to an unfinished task and supported by its documented basis. A confirmed extension supersedes only the paired task clock.

MD-F01 keeps Maryland’s specific renewal schedule unresolved. MD-F03 uses the signed filing date and can identify the federal adult-group scope when enrollment is documented. It does not compute payable services. MD-F02 never activates a Maryland work-reporting clock in this release. Maryland’s November 20 announcement describes a planned hold harmless period through June 30, 2027. Post-cutoff examples test the date boundaries and incomplete evidence. The code returns unresolved or unknown findings pending verified implementation terms, dates, case-specific requirements and consequences. Prospective examples make no eligibility, exemption or enforcement determinations. Q01–Q08 remain available for human review when material. [CMS hold harmless guidance](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26006.pdf), [Maryland announcement](https://health.maryland.gov/newsroom/Pages/Maryland%20to%20delay%20enforcement%20of%20new%20Medicaid%20work%20requirements%20through%20June%2030%2C%202027%2C%20helping%20Marylanders%20maintain%20coverage.aspx), [CMS renewal guidance](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26001.pdf), [CMS retroactivity guidance](https://www.medicaid.gov/federal-policy-guidance/downloads/cib111826.pdf)

## Development data and evaluation configurations

- `cases.jsonl` contains the narrative and Stage 1D operational facts. The scoped fact contract adds task-linked clocks, completion barriers, access events, coverage gap context and effective-date events. It is separate from the original synthetic case schema.
- `annotations.jsonl` contains authored provisional labels, review reasons, policy rule references and scenario coverage tags. The structural checker independently recomputes winning criteria from the structured case facts.
- `arm-a.json` prepares narrative and assessment date. `arm-b.json` adds deterministic rule findings and clock evidence. Both use the same rubric and recorded provider settings. The offline adapter emits a Jev state object and a serialized LLM human message with identical field values. It never sends the private annotations, criterion IDs, review answers or a computed priority. Independent model calls require a separately approved execution step.
- `manifest.json` records SHA-256 for source and release artifacts. `validation_report.json` records coverage and payload checks.

## Reproduce and verify

Run from the CoverageSignal project root. No provider credentials are needed.

```sh
fresh=$(mktemp -d)
python -m scripts.generate_stage1d_development --output "$fresh"
python -m scripts.generate_stage1d_development --verify benchmark/stage1d/v0.2.0
diff -qr benchmark/stage1d/v0.2.0 "$fresh"
```
