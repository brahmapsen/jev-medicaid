# CoverageSignal Stage 1E publication benchmark v1.0.0

This frozen release contains 300 new synthetic held-out cases and 90 blinded review rows. Case labels are provisional. Publication and model execution await separate approval. Earlier datasets, configuration and evaluation results retain their existing paths and hashes.

## Configuration

The freeze contains rubric v0.2.0, Maryland catalog v0.1.0 and its unresolved questions, the two evaluation arm configurations, exact provider instruction strings, and the confidence and abstention rules. The manifest records generator v0.3.0, software inputs, seeds, creation timestamp and SHA-256 digests.

Arm A supplies narrative and assessment date. Arm B adds the same deterministic rule findings and clock evidence to both the Jev state and the GPT-4o-mini user message. The exact user-message serialization is specified in each arm. The models are `jev-1.14.0` and `gpt-4o-mini`. Both use the prespecified experimental threshold of 0.85. Jev additionally abstains on tied priority probabilities. An uncertain Jev review prediction, either model’s affirmative review decision, or a provider error prevents acceptance under the frozen routing rules.

The prospective work-reporting cases exercise unresolved applicability. The policy layer supplies no Maryland work eligibility, exemption or enforcement result. Operative ordinary dates in those cases are explicitly documented synthetic facts.

## Data and separation checks

`cases.jsonl` contains structured facts. `narratives.jsonl` contains the narrative export. Private `annotations.jsonl` contains provisional priorities, scenario membership, mentions of policy rules with applicability status, and labeling rationales. All cases have multiple scenario factors. The 24 new template families deliberately reuse rubric triggers across distinct administrative events. The underlying scenario family is a dependence group for any future uncertainty analysis.

The duplicate audit compares the new narratives with all 560 earlier cases across Stage 1B, the exploratory 200, the previous 300-case holdout, and the Stage 1D audit and development examples. It checks normalized exact matches, scenario-family identifiers where present, and number/date/amount-masked word trigram Jaccard similarity on full text and on the new scenario episode against earlier narratives. It separately compares masked pending-action bigrams where standalone historical actions exist. The configured near-duplicate threshold is 0.45. The scenario inventory uses new specific administrative mechanisms and actions. Lexical thresholds can miss semantic paraphrases. Priority triggers such as an extension or a coverage gap recur by design.

## Independent labeling

Send each reviewer their own copy of `human_labeling.csv` and `reviewer_instructions.md`. The instructions contain the reviewer-facing operational rubric without case-level criterion annotations. The worksheet order is randomly shuffled. The 90-case sample includes 30 cases per provisional priority and 3–4 cases per primary scenario type within each priority. Keep the sample strata, generator labels, other reviewers’ submissions and model outputs private during independent review.

Save completed copies outside this release. Calculate pre-adjudication agreement before any discussion or reconciliation.

```sh
release=benchmark/stage1e/v1.0.0
python -m scripts.stage1e_agreement "$release/human_labeling.csv" "$release/annotations.jsonl" reviewer-a.csv reviewer-b.csv
```

The second reviewer is optional. The private report distinguishes human–generated-label agreement from human–human agreement. It reports unweighted Cohen’s kappa, exact agreement, counts and the confusion matrix for complete pairs. It sends missing labels, uncertainty flags and disagreements to the adjudication list. A reviewer flag with a valid priority stays in the paired metrics and also appears in the adjudication list. Reviewers should adjudicate using case evidence and the frozen rubric. Preserve the original worksheets and report the provenance of any adjudicated reference separately.

## Reproduction

Run from the CoverageSignal project root using the Python version recorded in the manifest. Preserve the original blank worksheet and all frozen artifacts. Reproduce in a fresh directory.

```sh
release=benchmark/stage1e/v1.0.0
fresh=$(mktemp -d)
timestamp=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["created_at"])' "$release/manifest.json")
python -m scripts.generate_stage1e_benchmark --verify "$release"
python -m scripts.generate_stage1e_benchmark --output "$fresh" --created-at "$timestamp"
diff -qr "$release" "$fresh"
```

Use the versioned release as frozen evidence. Keep any future predictions, human submissions and reports outside it. Changes to cases or evaluation configuration require a new release and fresh evaluation authorization.
