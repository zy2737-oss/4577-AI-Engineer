# Relay — Final Deliverables

Submission entry point for the IEOR E4577 capstone. The five deliverables below follow the supplied Capstone Submission Instructions. All items are due on Demo Day.

The prototype, datasets and recorded results remain in their existing repository locations. Clone the **whole repository**, not just this directory, to run Relay. Links below avoid maintaining duplicate copies of the application and video.

| Required deliverable | Submission material | Status |
| --- | --- | --- |
| 1. Working prototype, reproducible setup, evaluation set and results | [Run instructions](working-prototype.md), [application](../app.py), [pinned application dependencies](../requirements-relay.txt), [results](../docs/experiment-results.md) | Fresh isolated Python 3.11 installation and keyless report checks passed on this Mac; see audit. |
| 2. Product brief: what, who, workflow, design decisions, architecture diagram and rejected alternatives; **four pages maximum** | [PDF](product-brief.pdf) · [Markdown](product-brief.md) | **4 pages**; includes architecture and alternatives. PDF generated from Markdown. |
| 3. Presentation deck: problem, solution, full vision, before/after user story and technical diagram | [Presentation link and checklist](presentation-deck.md) | [11-slide PDF export](presentation-deck.pdf) included alongside the Canva link. |
| 4. Backup demo video, **3–5 minutes** | [Watch/download MP4](../docs/media/relay-demo.mp4) | Included; approximately 3 minutes 24 seconds, 1080p with audio. |
| 5. Technical appendix: model choices, data sources, context/prompt strategy and engineering decisions | [PDF](technical-appendix.pdf) · [Markdown](technical-appendix.md) | **9 pages**, regenerated from Markdown and audited against saved evidence. No appendix page limit is stated. |

## Submission checks

- [x] Product brief has four pages, an architecture diagram and technical alternatives.
- [x] Product brief and technical appendix PDFs are generated from their Markdown sources.
- [x] Recorded results and key technical claims checked against repository evidence.
- [x] Presentation PDF included (11 slides).
- [x] Pricing aligned: free Community and proposed Managed service at 20% of verified net savings.
- [x] Submitted deck corrected: $928 after the illustrative fee, and Astra cost per correct marked unknown.
- [x] Fresh Python 3.11 environment on this Mac installed successfully; dependency check and all 33 tests passed.
- [x] Published benchmark, holdout and stress reports opened without credentials or API calls.
- [x] Video fully decoded, PDF rendering checked and public GitHub access verified.
- [ ] Rehearse on the actual presentation computer, including sound, display and links.
- [ ] Apply slides 7 and 8 corrections to Canva if presenting from the editable deck. The repository PDF is corrected.

See [audit evidence and limitations](submission-checks.md). A fresh virtual environment on this Mac is not a separate-machine or cross-platform test.

## Evidence limits

The 300-question evaluation includes model-assisted source review, not established independent human consensus. Its locked review and post-lock FinQA-key scoring differ. The recorded decision does **not** authorize a model switch. One Astra retry cost remains unreconciled. The 20-question stress set is fictional, not customer-private data. See the [full experiment report](../docs/experiment-results.md).

## Package provenance

Audited December 12, 2026 using application snapshot `5e67954` and the published experiment records. PDFs and Markdown in this directory are the submission copies. Original local downloads and editable Canva files are not automatically synchronized. Only test timeouts were changed in code; recorded experiments remain intact.
