# Study status

Relay opens a recorded OpenAI benchmark on 50 source-verified FinQA test questions. Its 150 requests yielded 47/50 for GPT-6 Luna, 50/50 for GPT-6.2 Sol and 50/50 for GPT-6.2 Astra. Sol matched Astra while costing 75.6% less at standard rates on these questions. [Recorded results and sources](../data/finqa/benchmark50/README.md)

The guided evaluation supports 5-, 10- and 30-question live pilots, resumption with a local spending ledger, blind review, report locking and a fresh-question test. The rebuilt 300-question holdout replaced 79 questions from 37 previously exposed reports and has 150 one-step and 150 multi-step questions. It shares no source reports with the development set or recorded benchmark. Independent teammate review and subsequent holdout collection are pending.

| Risk | Handling |
| --- | --- |
| Shared model errors | Randomly audit matching answers and weight them by their sampling probability. |
| Public benchmark exposure | Use new, hand-verified examples as a separate stress test. |
| Uncertain human label | Record the evidence, flag the case, and obtain a second reviewer before locking. |
| Wide intervals or uncertain spend | Withhold a switch when cost or quality evidence is insufficient. |
| Class internet or provider access | Open the recorded benchmark locally without making provider calls. |
