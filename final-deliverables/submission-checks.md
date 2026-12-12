# Submission audit — December 12, 2026

## Results

| Checklist item | Result | Evidence and boundary |
| --- | --- | --- |
| Product brief page limit | PASS | Regenerated PDF has 4 pages. |
| Architecture and alternatives in brief | PASS | Page 1 includes implemented architecture; page 2 compares five choices and rejected alternatives. |
| PDF/Markdown consistency | PASS | Brief and appendix PDFs are regenerated from their Markdown sources with `tools/render_documents.py`; the brief diagram renders the same flow. Appendix is 9 pages. |
| Factual consistency | PASS within repository scope | Recomputed locked holdout report exactly equals its published JSON; benchmark and stress summaries reproduce. Model-assisted review, public-key differences and unknown charges remain explicit. No independent re-review of all source answers or fresh provider catalog/pricing verification was performed. |
| Presentation included | PASS | 11-page PDF remains included; architecture is on slide 6. |
| Pricing alignment | PASS | Free Community; proposed Managed service at 20% of verified net savings. Verification/billing remains a roadmap. |
| After-fee arithmetic | PASS in submitted PDF | Slide 8 now says $928 rather than $961: $1,160 × 80%. Brief uses the same illustrative fee base and flags deductions. |
| Astra cost per correct | PASS in submitted PDF | Slide 7 now says Unknown with a note about the unreconciled retry. A local reservation is not a provider-confirmed cost or guaranteed upper bound. |
| Fresh environment | PASS on this Mac | New isolated Python 3.11.2 virtual environment installed from `requirements-relay.txt`; `pip check` passed. This is not a separate clean physical machine or Windows/Linux validation. |
| Tests | PASS | 33/33. Initial run hit a three-second Streamlit UI startup timeout. Two UI tests now specify 30 seconds; final full suite passed. Application behavior was not changed. |
| Keyless report access | PASS | Streamlit AppTest opened the benchmark, published 300-question decision and 20-question stress report with credentials disabled and API-client creation blocked. |
| Video integrity | PASS | Entire H.264 video and AAC stereo audio decoded without errors; 1920×1080, approximately 3:24. |
| Deck readability and repository access | PASS | PDFs rendered and inspected; public GitHub submission folder returned HTTP 200 without authentication. |
| Actual presentation-room rehearsal | PENDING | Speaker output, projector, live Canva access and presentation-mode clicks require the actual presentation setup. Decoding is not an audible playback test. |
| Editable Canva synchronization | PENDING | Corrections were applied to the submitted PDF, not the editable Canva deck. Update slides 7 and 8 in Canva before presenting from Canva; use the corrected repository PDF otherwise. |

## Reproduced results

- 50-question benchmark: Luna 48/50, Sol 50/50, Astra 50/50.
- 20-question stress test: Luna 18/20, Sol 20/20, Astra 20/20.
- 300-question locked report: Luna 90.0%; Sol and Astra 92.7%; no selection. Astra accuracy lower bound 87.7%; Luna paired gap lower bound -5.67 percentage points.
- Original locked records were not changed. Statistical confidence does not establish that the model-assisted references are error-free.

## Reproduction

From the repository root in a newly created environment:

```sh
python -m pip install -r requirements-relay.txt
python -m pip check
python -m unittest discover -s tests -v
python -m relay benchmark
```

`requirements-validated-macos-py311.txt` records the resolved packages from this audit. It is an environment snapshot for macOS/Python 3.11, not a promised cross-platform lockfile.

To regenerate the two documents, install ReportLab in a separate document-build environment and run:

```sh
python final-deliverables/tools/render_documents.py
```

No new paid model requests were made during this audit. The app source and recorded experiment artifacts are unchanged; only UI test timeouts and submission materials were updated.
