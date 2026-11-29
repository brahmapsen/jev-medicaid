# Original 200-case retrospective

This run applies the frozen Stage 3B narrative-informed pipeline to the original Maryland MAGI cases. The 300 Stage 1E cases informed development of that pipeline. The run uses the frozen provider model versions.

The 200 reference labels are the original rubric v0.1.0 generator labels. The classifier retains rubric v0.2.0. This comparison uses previously evaluated synthetic data, and a score difference from Stage 3C can reflect case mix, narrative format and rubric version. Neither corpus has independently validated ground truth.

Original reference distribution {'P3_ROUTINE': 56, 'P2_PRIORITY': 98, 'P1_URGENT': 46}.

| Metric | Jev | GPT-4o-mini |
| --- | ---: | ---: |
| Completed cases | 200/200 | 200/200 |
| Raw P1 recall | 39/46 (84.8%) | 33/46 (71.7%) |
| Raw P1 precision | 27.7% | 57.9% |
| Raw overall agreement | 45.0% | 59.0% |
| Raw macro F1 | 0.425 | 0.529 |
| Final P1 recall | 84.8% | 71.7% |
| Final overall agreement | 45.0% | 59.0% |
| Safety overrides | 0 | 0 |
| Human review | 100.0% | 100.0% |
| Accepted agreement | N/A (n=0) | N/A (n=0) |
| Estimated API cost | $0.08365 | $0.14921 |
| Stage 3C raw P1 recall | 100.0% | 100.0% |
| Stage 3C raw agreement | 85.5% | 66.5% |
| Original test 40 · raw agreement | 50.0% | 70.0% |

## Evidence and error patterns

The frozen extractor found a pending task in 0/200 original narratives and supported an operative clock in 0/200. It found 0 urgent operative clocks. Stage 3C supported an operative date in all 200 cases. The extraction difference indicates a narrative-format or task-linking sensitivity. It does not independently show the original cases are harder or clearer.

- **jev** classified 3 P1 references as P2, 4 as P3, and 1 P2 references as P3. It predicted P1 on 141 cases, including 102 false P1 choices. Errors or missing outputs for 0 cases. P1 recall by criterion U1 15/22, U2 20/20, U3 4/4.
- **llm** classified 13 P1 references as P2, 0 as P3, and 5 P2 references as P3. It predicted P1 on 57 cases, including 24 false P1 choices. Errors or missing outputs for 0 cases. P1 recall by criterion U1 14/22, U2 15/20, U3 4/4.

The original text commonly uses “Pending action:” and “The current action date is …”. The frozen parser expects a different task-marker format and narrower clock wording. The missing pending task independently requires review in the frozen router. Both models still received the complete original narrative. See the saved evidence for each case.

[Predictions for Jev](predictions_jev.csv) · [Predictions for GPT-4o-mini](predictions_llm.csv) · [Disagreements](disagreements.csv) · [Metrics](metrics.json) · [Input hashes and exact configuration](manifest.json)

To reproduce the statistics from the saved responses, run `python -m scripts.run_original_200 --report-only` from the project root.
