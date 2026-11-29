# Stage 3E-B safety stop

The revised extractor recognized 191/191 genuine operative dates on the unchanged Stage 3D corpus, compared with 45/191 for the frozen baseline. Precision on the corpus was 191/191. Current-action-date changed from 0/64 to 64/64, agency notice from 40/63 to 63/63, and completed-by wording from 5/64 to 64/64. Both clocks were retained in all 12 competing-clock cases. The 58 urgent deadline references had the correct date. Four missing receipt cases stayed unresolved.

## Failing negative control

A signed application is pending. A separate sentence says the agency documented an **appointment extension** from November 16 to November 18. No operative application deadline is stated. The extractor nevertheless assigns November 18 and calculates three days remaining. With a lower raw P2 decision the frozen safety gate then recommends P1 and sends it for review. The [saved control](safety_stop.json) contains the complete text and local routing result.

The generic application extension expression permits the word “extension” without identifying the extended task. The extension branch runs before the incidental appointment filter. The presence of a signed application elsewhere then allows the appointment date to be linked to the application. The needed next check is an explicit processing or same-task application extension, with this negative control and an equivalent valid processing extension as paired regressions.

## Execution status

The live run began after the initial offline gate passed. The supplemental control was checked during execution. The run was terminated when the false urgency behavior was confirmed. No final two-provider benchmark metrics were computed. The frozen candidate was left as executed.

| Provider | Persisted results | Valid predictions | Known-usage estimate |
| --- | ---: | ---: | ---: |
| jev | 200/200 | 200 | $0.07384 |
| llm | 59/200 | 59 | $0.03479 |

Checkpoint totals may exclude already dispatched requests. These are estimates from saved usage, and provider billing was unavailable.
