# Study status

The software includes an offline fixture, a five-question live pilot, room for larger development runs, and a 300-question report-disjoint held-out set. A local spending ledger and snapshots support interruption and resumption. An engineer can review disagreements, audit agreements, lock the result, inspect the public reference, and apply a qualifying model to a new question. A fresh checkout starts with no recorded live results.

Before drawing conclusions, the team should verify model access on its project, run the pilot, independently check the scoring policy, and complete the blinded held-out study. Review disagreements about percentage-point units, scaling and precision. The public comparison key uses a reproducible approximation for normalized units. Record corrections separately with source evidence. The pilot is too small to estimate the commercial savings of a deployment.

| Risk | Handling |
| --- | --- |
| Shared model errors | Randomly audit matching answers and weight them by their sampling probability. |
| Public benchmark exposure | Use new, hand-verified examples as a separate stress test. |
| Uncertain human label | Record the evidence, flag the case, and obtain a second reviewer before locking. |
| Wide intervals or uncertain spend | Withhold a switch when cost or quality evidence is insufficient. |
| Class internet or provider access | Use the bundled simulated comparison or reopen a saved live run locally. |
