# Maryland MAGI adults — Stage 1A policy findings

Research cutoff: **November 15, 2026 (America/New_York)**. Status: **pending your policy review**. This is source research for a synthetic public benchmark, not an eligibility determination or an approved priority rubric.

The companion [rule catalog](maryland_magi_rules.json) contains 27 non-executable research entries, citations, coverage groups, required inputs, effective-date qualifications and unresolved questions. [Proposed case schema](synthetic_case.schema.json) defines facts for later stages. Nothing here is imported into the existing API, database, fictional demo rules, Jev or OpenAI workflows.

## Scope and dates for review

Start with the **adult expansion group**, rather than treating every adult evaluated using MAGI as the same coverage group. Maryland lists adults aged 19 through 64, without Medicare A/B, at a base 133% FPL standard. Parents/caretakers have a separate listed group. Dependent-child coverage conditions also matter. CMS describes adult expansion as nonpregnant. Sources: [COMAR .03A](https://regs.maryland.gov/us/md/exec/comar/10.09.24.03), [CMS SMD 26-001, pp.3–4](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26001.pdf).

**Proposed benchmark observation date: 2026-11-15**, with policy window October 1–November 15, 2026, subject to your approval. This captures current immigration changes and avoids applying 2027 requirements prematurely. Future-dated deadlines may be recorded, but extending policy assertions beyond the research cutoff requires rechecking the sources. No cases are generated now.

Children, pregnant/postpartum people, and parents/caretakers remain explicit schema extensions. Their distinct thresholds, continuous-coverage provisions, transitional coverage and routing require separate research before inclusion. In particular, adults aged 19–20 can intersect child-related pathways; do not force all such cases into expansion.

## Income findings

Maryland's published **adult monthly** amounts, effective **February 1, 2026**, are:

| Applicant's MAGI household size | Published monthly USD |
| --- | ---: |
| 1 | 1,835 |
| 2 | 2,490 |
| 3 | 3,142 |
| 4 | 3,795 |
| 5 | 4,449 |
| 6 | 5,102 |
| 7 | 5,755 |
| 8 | 6,409 |

Sources: [MDH income table](https://health.maryland.gov/mmcp/eligibility/Pages/incomelimits.aspx), corroborated by [Maryland Health Connection](https://www.marylandhealthconnection.gov/how-to-enroll/medicaid/). MHC explicitly calls its figures approximate. MDH directs households above eight to seek assistance; no extrapolation is authorized in this catalog.

The five-percentage-point disregard is conditional, not 5% of earnings, and must not be added a second time to an inclusive table. MAGI has no asset test. [42 CFR 435.603(d)(4), (g)](https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-C/part-435/subpart-G/section-435.603).

**Boundary issue Q01:** the 2026 contiguous-state annual FPL is $15,960 for one person and $21,640 for two, adding $5,680 per additional person. Thus `15960 × 1.38 / 12 = 1835.40`, and `21640 × 1.38 / 12 = 2488.60`; these do not consistently reproduce Maryland's published dollars. These calculations illustrate the unresolved discrepancy, not replacement thresholds. Source: [HHS notice, p.1798](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00755.pdf). Exact cent-level boundary eligibility must remain unresolved until Maryland's method is confirmed. Preserve income cents and the table version.

**Budget issue Q02:** federal applicants use current monthly income; current-beneficiary budgeting permits a state election. Maryland .07F(1) describes projecting regular MAGI income over twelve months. The applicable state-plan election and reconciliation were not established. Store monthly and projected figures separately; do not silently annual-average variable earnings. [42 CFR 435.603(h)](https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-C/part-435/subpart-G/section-435.603), [COMAR .07F](https://regs.maryland.gov/us/md/exec/comar/10.09.24.07).

Wages, net self-employment and unemployment are generally included; child support, gifts and SSI excluded. This is a bounded component list, not a full tax calculator. [MHC income guidance](https://www.marylandhealthconnection.gov/health-coverage/calculateincome/). Maryland separately identifies receipt-month lump sums and education-use scholarships; unusual lottery/tribal income needs further review. [COMAR .07B](https://regs.maryland.gov/us/md/exec/comar/10.09.24.07).

## Household composition

Determine household **per applicant**, from expected tax relationships and applicable nonfiler rules. A co-resident spouse counts even with separate returns; roommates are not automatically household members. [COMAR .06-1B](https://regs.maryland.gov/us/md/exec/comar/10.09.24.06-1).

Federal dependent exceptions, custody and filing obligations affect household/income treatment. The schema retains those facts rather than accepting a naked household-size number. Maryland's optional nonfiler student-age election remains unverified (Q03). [42 CFR 435.603(d), (f)](https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-C/part-435/subpart-G/section-435.603).

## Applications, renewals and deadlines

These are separate clocks, not interchangeable “days left” fields:

| Workflow | Verified finding | Authority and qualification |
| --- | --- | --- |
| Application filing | Signed application receipt establishes filing date; electronic, telephone and written channels | [COMAR .04D, F](https://regs.maryland.gov/us/md/exec/comar/10.09.24.04) |
| Maryland application processing | 10 days at local health department; 30 days otherwise at Department/designee; documented extensions possible | [COMAR .04I(1)–(6)](https://regs.maryland.gov/us/md/exec/comar/10.09.24.04); unknown route must stay unknown |
| Federal non-disability processing | Maximum 45 days with unusual-circumstance exceptions; no waiting period or denial solely for agency delay | [42 CFR 435.912(c), (e)–(g)](https://www.ecfr.gov/current/title-42/section-435.912); does not erase shorter state standards |
| 2026 periodic renewal | Annual baseline; attempt renewal from reliable agency information first | [42 CFR 435.916(a)](https://www.ecfr.gov/current/title-42/section-435.916) |
| Response to renewal form | Federal minimum 30 days from form date; Maryland says 60 days | [Federal rule](https://www.ecfr.gov/current/title-42/section-435.916), [MDH renewal guidance](https://health.maryland.gov/mmcp/eligibility/Pages/renew.aspx); keep actual notice dates |
| Procedural-termination reconsideration | Return within 90 days after termination: reconsider without new application; longer state period unverified | [42 CFR 435.916(a)(3)(iii)](https://www.ecfr.gov/current/title-42/section-435.916); not automatic approval or restoration |
| Change reporting | Income/household changes within 10 days | [MDH Report Changes](https://health.maryland.gov/mmcp/eligibility/Pages/renew.aspx); late report is not itself a benchmark denial |
| General adverse-action notice | Ordinarily at least 10 days before action; specified exceptions | [42 CFR 431.211](https://www.ecfr.gov/current/title-42/section-431.211); not an appeal deadline |

Successful automatic renewal does not require returning paperwork. Notice issue, due, return, eligibility-period end and actual termination are distinct. [MDH renewal guidance](https://health.maryland.gov/mmcp/eligibility/Pages/renew.aspx). Weekends/holiday adjustments and specific notice exceptions were not verified; retain supplied dates rather than inventing arithmetic conventions.

CMS's March 2026 guidance explicitly accounts for the statutory moratorium on specified 2024 enrollment-rule provisions. A newer publication date alone does not establish that every 2024 procedural change applies. [SMD 26-001, footnote 4](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26001.pdf).

## Verification and access-related circumstances

Electronic information and reasonable compatibility come before demanding documents. Both attested and electronic income being on the same side of the applicable standard meets the federal compatibility provision; cross-threshold differences need appropriate resolution. Missing a file is not necessarily missing verification. Maryland's numeric tolerance and ordinary proof-request interval were not verified. [42 CFR 435.952(b)–(c)](https://www.ecfr.gov/current/title-42/section-435.952).

Case-specific self-attestation exceptions exist for unavailable documentation, including homelessness, domestic violence and disaster; statutory citizenship/immigration requirements remain distinct. Discrepancy alone does not authorize adverse action without the required process. [42 CFR 435.952(c)(3), (d)](https://www.ecfr.gov/current/title-42/section-435.952).

MHC lists alternatives including current pay stubs, employer letters, business records and income affidavits; residency evidence can include affidavits, leases or utility bills. Its linked checklist has an **August 2025 footer despite a 2019 URL**. Use it for evidence examples, not present-day substantive immigration eligibility. [MHC checklist, pp.1–2](https://www.marylandhealthconnection.gov/wp-content/uploads/2019/04/MHC_Factsheet_VerificationChecklist.pdf). MHC provides separate no-income, fluctuating-income and residency affidavit links. [Submit Documents](https://www.marylandhealthconnection.gov/after-you-enroll/submit-documents/).

Citizenship/immigration verification may involve a **90-day reasonable-opportunity period measured from notice receipt**, with a five-day receipt presumption and conditional extensions. Otherwise-eligible people receive benefits during the applicable period. This is not a 90-day rule for all missing income documents. [42 CFR 435.956(a)–(b)](https://www.ecfr.gov/current/title-42/section-435.956).

Residency can exist without a fixed address; age-specific and temporary-absence rules apply. [42 CFR 435.403(h)–(j)](https://www.ecfr.gov/current/title-42/section-435.403). Housing instability can therefore explain a verification/contact barrier without implying nonresidency. Medication access, upcoming care, language and contact barriers are facts reserved for Stage 1B judgment; no legal priority ranking is inferred here.

## Immigration changes and future requirements

Effective **October 1, 2026**, Maryland describes full adult eligibility categories including qualifying LPRs, Cuban/Haitian entrants and COFA migrants, with child and pregnancy exceptions. LPR waiting-period exceptions and under-21 pathways need case-specific review. [MDH stakeholder FAQ](https://health.maryland.gov/mmcp/eligibility/Documents/Changes-Noncitizen-FAQ_Stakeholder.pdf), [MHC eligibility FAQ](https://www.marylandhealthconnection.gov/faq/can-i-apply-for-medicaid/). Neither an EAD nor absence of proof establishes substantive eligibility. The catalog does not implement a complete immigration decision tree or Emergency Medicaid pathway.

The following are **future entries quarantined from initial cases**:

- **2027 renewals:** CMS limits six-month renewals to the applicable expansion population, with specified tribal exemptions and transition options. Other MAGI groups remain annual. Maryland's generic MHC changes page says all Marylanders, which is too broad for rule encoding. Maryland's transition election was not verified. [CMS SMD 26-001](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26001.pdf), [MHC changes page](https://www.marylandhealthconnection.gov/whats-new/).
- **2027 community engagement:** CMS describes the federal January 1 start. A **November 13, 2026** letter offers a state-elected, CMS-approved hold-harmless period through June 30, 2027; it is not an automatic nationwide postponement. Maryland's election/approval was not verified. The letter also acknowledges a recently vacated regulatory provision. Re-research before defining future activity/exemption labels. [CMS implementation page](https://www.medicaid.gov/resources-for-states/working-families-tax-cut-legislation/community-engagement), [SMD 26-006, pp.2–3](https://www.medicaid.gov/Federal-Policy-Guidance/Downloads/smd26006.pdf).
- **2027 retroactivity:** CMS describes an adult-expansion maximum of one month for applications on/after January 1, 2027. This differs from the two-month provision for other groups. Excluded from initial cases. [SMD 26-001, footnote 16](https://www.medicaid.gov/federal-policy-guidance/downloads/smd26001.pdf).

## Proposed extensible data contract

The schema is a review artifact, not a database migration or generation script. It separates:

| Section | Facts preserved |
| --- | --- |
| `person` | Age, pregnancy/postpartum extension, Medicare, residency, legal-status category and relevant dates |
| `household` | Member relationships, co-residence, expected tax unit, custody, filing obligations, per-person derived size |
| `income` | Components in cents, owner, period/frequency, gross/net, countability, evidence, monthly/projected values and budget basis |
| `workflow` | Application/renewal, coverage group, receiving agency, all separate notice/deadline/return dates, ex parte result, extensions |
| `verification` | Electronic checks, discrepancy, requested alternatives, actual deadlines, receipt basis, submissions and assistance |
| `changes` | Occurred/reported dates and old/new facts |
| `circumstances` | Housing, communication and care/medication access facts, without labels or invented clinical conclusions |

Null means unknown, never zero income or a negative finding. Array-member contracts are specified; cross-field household calculations and date consistency checks belong to the later generation stage. The schema allows future coverage groups explicitly but does not supply unresearched rules for them. Household members need not all be applying for benefits; do not require nonapplicants' immigration disclosures. Nonapplicant SSNs are voluntary, and MAGI applications cannot require in-person interviews. [42 CFR 435.907(d)–(g)](https://www.ecfr.gov/current/title-42/section-435.907). Complete applicant SSN exceptions/issuance procedures and incarceration pathways remain unverified for automated application.

Later, case facts, narratives and private annotation/review files should be separate, joined by case ID. Rule IDs/versions, provisional priority, rationale and disagreement metadata belong in annotations, never in the beneficiary narrative. **No P1/P2/P3 definitions, sample labels or records are created in Stage 1A.**

## Provenance and review limitations

The JSON catalog is the field-level source of truth. Each entry records source IDs resolving to URLs, sections, access date, authority, coverage groups, required input fields, verification status and effective-date caveats. All entries are pending user review and non-executable. This review used official Maryland/CMS/eCFR/HHS sources; search-result news and third-party policy summaries are not catalog authorities.

For undated current regulations/guidance, `effective_date: null` explicitly flags an unverified original effective date. The review date is not substituted. An open-ended `valid_through` is not a promise the policy remains unchanged. The eCFR pages inspected reported updates through November 10–12, 2026; this is not independent legal certification through the research cutoff. Full approved state-plan reconciliation, all amendments/transmittals, litigation review and agency confirmation remain incomplete.

Open questions **Q01–Q10** are retained in JSON. Before generating definitive boundary-related labels, resolve dollar rounding and budgeting, or explicitly leave those eligibility facts unresolved. Before expanding populations/time periods, verify their separate rules. Policy ambiguity is separate from operational human-review criteria, which await Stage 1B approval.

## Validation and next stage

Run locally, without database credentials or provider calls:

```bash
cd /home/bsen/hlth/cipprojs/cvrg
.venv/bin/python policy/validate_artifacts.py
```

Validation checks JSON structure, IDs, official-source references, dates, catalog-to-schema input paths, published tables and the absence of executable rules or priority labels. It does not certify legal accuracy or independently validate labels.

**Stop at Stage 1A.** After policy approval, Stage 1B will define the separate operational priority rubric and 15 proposed examples for another review. Full synthetic generation remains Stage 1C.
