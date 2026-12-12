# Private-style financial QA stress test

Twenty newly authored, fictional financial-report excerpts with changed figures and explicit precision requirements. These are controlled examples of realistic analyst questions. They are kept separate from the public FinQA benchmark and the 300-question FinQA holdout. No private company data or provider credentials are included.

- questions.json contains exactly the inputs supplied to models.
- answer-key.json defines the expected value, unit and precision before model collection.
- source-audit.json lists the arithmetic used to establish each reference from the excerpt.

All twenty questions require multi-step reasoning, including working-capital calculations, currency adjustment, margin changes, consolidated adjustments, diluted EPS and debt interest. The shared numeric scorer uses the inclusive absolute-tolerance rule. Report stress-test results separately from the public holdout and retain the raw model responses.
