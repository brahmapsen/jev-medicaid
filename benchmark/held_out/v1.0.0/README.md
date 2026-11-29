# CoverageSignal AI held-out Jev benchmark v1.0.0

This release contains 300 new synthetic Maryland MAGI adult cases observed on 2026-11-15. The 200 earlier cases and their exploratory evaluation remain at [dataset v0.1.0](../../../datasets/maryland_magi_adults/v0.1.0) and [exploratory evaluation](../../../evaluation/benchmark_report.md). No holdout inference has been run. The synthetic labels are provisional. Two independent reviews and adjudication are planned for the 90-case subset. Report agreement with provisional labels on all 300 separately from any future results against adjudicated labels on the subset.

## Release contents

- `cases.jsonl` contains structured facts. `narratives.jsonl` contains case IDs and evidence text. The assessment date common to all cases is in the manifest. `annotations.jsonl` contains private provisional labels, scenario IDs and rationales.
- `human_labeling.csv` is the blank blinded worksheet. Each provisional class contributes 30 cases sampled without replacement with a fixed seed, followed by a shuffle.
- `frozen/` contains exact prompt strings, configuration and decision rules, the rubric, the policy catalog and the case schema. `manifest.json` records creation time, versions, generation parameters and SHA-256 digests. The manifest is excluded from its own file digest inventory. `validation_report.json` records integrity and overlap checks.

## Independent labeling

1. Make separate copies of `human_labeling.csv` for two reviewers. Send each reviewer only their worksheet and [the reviewer instructions](reviewer_instructions.md). Keep the private annotations, case metadata, provisional class distribution, model output and this operator README from reviewers.
2. Ask both reviewers to work independently from the narrative and assessment date. Assign exactly one priority using `P1_URGENT`, `P2_PRIORITY` or `P3_ROUTINE`. Keep case IDs, narrative and assessment date intact. Use reviewer notes to document ambiguity and the facts that informed the decision. Leave priority blank if the case cannot be labeled and explain why in the notes.
3. Save the returned copies outside the frozen release. Run the following command from the project root before any adjudication. Keep the output and original submissions in a separate private review location.

   ```sh
   python -m scripts.reviewer_agreement benchmark/held_out/v1.0.0/human_labeling.csv /path/to/reviewer-a.csv /path/to/reviewer-b.csv
   ```

4. Report observed agreement, unweighted Cohen's kappa, the number of complete pairs and the disagreement matrix. Blank priorities are counted as missing and excluded from paired statistics. Kappa is undefined when there are no complete pairs or expected agreement is one. A third reviewer should adjudicate disagreements and unlabelable cases against the frozen rubric and record the final priority or exclusion with a reason. Preserve the independent labels and agreement results.

## Reproduction and overlap audit

Run from the CoverageSignal project root. The generator uses the Python standard library. Use the Python version recorded in the manifest for byte-for-byte verification. Use a fresh directory for each reproduction.

```sh
release=benchmark/held_out/v1.0.0
fresh=$(mktemp -d)
created_at=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["created_at"])' "$release/manifest.json")
python -m scripts.generate_held_out_benchmark --verify "$release"
python -m scripts.generate_held_out_benchmark --output "$fresh" --created-at "$created_at"
diff -qr "$release" "$fresh"
```

The held-out extension reuses the exploratory record scaffold, rubric annotation and integrity checks. It uses 10 new administrative mechanisms and actions, with ten cases per priority within each template. Earlier templates concerned proof follow-up, review of submitted evidence, application processing, coverage gap or access follow-up, reconsideration, income and household issues, accommodations, deadline ambiguity or extension, electronic verification and status verification. The new scenarios use signature-page collection, recovery of a damaged scan, supersession of a renewal packet, ownership transfer, pharmacy identifier reconciliation, clinic enrollment file correction, batch export reconciliation, identity cross-reference repair, representative designation and signature-device compatibility. The benchmark retains the rubric's shared priority triggers, including deadlines, coverage gaps, access issues and completion barriers.

The audit compares every exploratory case with every holdout case. It checks case IDs, normalized narratives, scenario families and exact pending actions. It also checks masked narrative word trigrams and masked pending-action word bigrams with Jaccard similarity at 0.45, after normalizing numbers, dates and amounts. The report records the strongest match and pair count for each metric. The scenario review and lexical checks address template reuse. Semantic overlap can still escape a lexical test.

The study design balances class frequencies and reuses templates within the holdout. Treat the template as the unit of dependence for any future uncertainty estimates. The sample does not estimate Maryland case prevalence or operational accuracy. The policy catalog remains at its frozen historical research cutoff and carries its original review status.
