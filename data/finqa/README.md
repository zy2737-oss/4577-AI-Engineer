# Financial-report questions

This directory contains a classroom subset of Chen et al., *FinQA: A Dataset of Numerical Reasoning over Financial Data* (EMNLP 2021). The source is [FinQA at revision 0f16e286](https://github.com/czyssrs/FinQA/tree/0f16e2867befa6840783e58be38c9efb9229d742), distributed with its [upstream license](LICENSE).

| File | Contents |
| --- | --- |
| development.json | 50 questions from the public training file, 49 distinct company/year reports. The first five form the classroom pilot. |
| holdout.json | 300 questions from the labeled public test file, 167 distinct reports. |
| published-key.json | A separately normalized copy of the selected public labels for post-lock validation. Unit and rounding mappings are provisional. |

Each public row includes the original question ID, company/year report ID, one- or multi-step category, question, and the supplied report text/table. Only the question and excerpt enter the model request. The review interface does not load the published key until the user requests a cross-check after locking the review. A local user can independently open any public file.

Run `python data/finqa/rebuild.py` from the repository root to regenerate both sets and the published reference key using the pinned upstream revision. Alternatively use `--cache /path/to/upstream/dataset` with upstream train.json and test.json. The selection uses seed 4577, numeric answers with mappable units, and equal counts of one- and multi-step items in each split. The held-out reports are excluded from development. This filtered subset measures financial numerical reasoning on excerpts, with possible exposure to the public benchmark in model training.
