# Financial-report questions

This directory contains a classroom subset of Chen et al., *FinQA: A Dataset of Numerical Reasoning over Financial Data* (EMNLP 2021). The source is [FinQA at revision 0f16e286](https://github.com/czyssrs/FinQA/tree/0f16e2867befa6840783e58be38c9efb9229d742), distributed with its [upstream license](LICENSE).

| File | Contents |
| --- | --- |
| development.json | 50 questions from the public training file, covering 49 company/year reports. The first 5, 10 and 30 questions form the guided pilots. |
| holdout.json | 300 questions from the labeled public test file, covering 182 reports with zero overlap with development or the recorded benchmark. |
| published-key.json | A separately normalized copy of the selected public labels for post-lock validation. Unit and rounding mappings are provisional. |

Each public row includes the original question ID, company/year report ID, one- or multi-step category, question, supplied report text/table, answer unit and required decimal precision. The unit and precision contain no answer value and let collection, blind review and scoring use the same frozen rule. Only the question and excerpt enter the model request. The review interface does not load the published answer value until the user requests a cross-check after locking the review. A local user can independently open any public file.

Run `python data/finqa/rebuild.py` from the repository root to regenerate both sets and the published reference key using the pinned upstream revision. Use `--cache /path/to/upstream/dataset` with upstream `train.json` and `test.json` to rebuild locally, or `--output /path/to/new/folder` to compare a fresh rebuild.

The selection uses numeric answers with mappable units, seed 4577, and equal counts of one-step and multi-step items in each split. Seed 4578 replaces the original holdout's 79 overlapping questions within their existing difficulty groups, giving priority to additional source reports. The verified [50-question benchmark](benchmark50/README.md) has its own audited key. The 300-question set uses the provisional published key and remains pending for independent review.
