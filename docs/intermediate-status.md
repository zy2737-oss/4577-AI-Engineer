# Study status

Relay opens a recorded OpenAI benchmark on 50 source-verified FinQA test questions. Its 150 requests yielded 47/50 for GPT-6 Luna, 50/50 for GPT-6.2 Sol and 50/50 for GPT-6.2 Astra. Sol matched Astra while costing 75.6% less at standard rates on these questions. [Recorded results and sources](../data/finqa/benchmark50/README.md)

The app supports a five-question live pilot, larger runs, a local spending ledger, resumption, blind review, report locking and a fresh-question workflow. Next, reconcile independent teammate reviews and prepare a final holdout that excludes the 37 source reports shared by the prepared holdout and the recorded benchmark. The 50-question result measures performance on the screened questions.

| Risk | Handling |
| --- | --- |
| Shared model errors | Randomly audit matching answers and weight them by their sampling probability. |
| Public benchmark exposure | Use new, hand-verified examples as a separate stress test. |
| Uncertain human label | Record the evidence, flag the case, and obtain a second reviewer before locking. |
| Wide intervals or uncertain spend | Withhold a switch when cost or quality evidence is insufficient. |
| Class internet or provider access | Open the recorded benchmark locally without making provider calls. |
