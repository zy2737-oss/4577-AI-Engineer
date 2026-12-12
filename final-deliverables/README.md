# Relay — Final Deliverables

Submission entry point for the IEOR E4577 capstone. The five deliverables below follow the supplied Capstone Submission Instructions. All items are due on Demo Day.

The prototype, datasets and recorded results remain in their existing repository locations. Clone the **whole repository**, not just this directory, to run Relay. Links below avoid maintaining duplicate copies of the application and video.

| Required deliverable | Submission material | Status |
| --- | --- | --- |
| 1. Working prototype, reproducible setup, evaluation set and results | [Run instructions](working-prototype.md), [application](../app.py), [pinned application dependencies](../requirements-relay.txt), [results](../docs/experiment-results.md) | Code and recorded experiments included; a fresh-machine install has not been verified as part of this packaging task. |
| 2. Product brief: what, who, workflow, design decisions, architecture diagram and rejected alternatives; **four pages maximum** | [PDF](product-brief.pdf) · [Markdown](product-brief.md) | Updated supplied PDF is **4 pages**, meeting the page limit. An architecture diagram and explicit technical alternatives/tradeoffs still need to be included. The PDF and Markdown pricing sections have been updated; other Markdown sections remain an older draft. |
| 3. Presentation deck: problem, solution, full vision, before/after user story and technical diagram | [Presentation link and checklist](presentation-deck.md) | [11-slide PDF export](presentation-deck.pdf) included alongside the Canva link. |
| 4. Backup demo video, **3–5 minutes** | [Watch/download MP4](../docs/media/relay-demo.mp4) | Included; approximately 3 minutes 24 seconds, 1080p with audio. |
| 5. Technical appendix: model choices, data sources, context/prompt strategy and engineering decisions | [PDF](technical-appendix.pdf) · [Markdown](technical-appendix.md) | Current local draft included; 10 pages. No appendix page limit is stated in the supplied instructions. |

## Before submission

- [x] Product brief PDF meets the four-page limit.
- [ ] Include the architecture diagram and technical alternatives within the product brief.
- [ ] Review both documents for factual accuracy and make the PDF and Markdown versions consistent. These are snapshots of locally supplied drafts, not a new independent audit of every claim.
- [x] Include the supplied presentation PDF (`presentation-deck.pdf`, 11 slides).
- [x] Align brief pricing with the deck: free Community and proposed Managed service at 20% of verified net savings.
- [ ] Correct the deck's $961 after-fee example: $1,160 less 20% is $928 before re-test costs. The updated brief uses $928.
- [ ] Reconcile the deck's definitive Astra cost-per-correct figure with the unreconciled retry cost in the experiment report.
- [ ] Test the setup on a clean machine and open the published reports without an API key.
- [ ] Check video playback and deck access from the presentation computer.

## Evidence limits

The 300-question evaluation includes model-assisted source review, not established independent human consensus. Its locked review and post-lock FinQA-key scoring differ. The recorded decision does **not** authorize a model switch. One Astra retry cost remains unreconciled. The 20-question stress set is fictional, not customer-private data. See the [full experiment report](../docs/experiment-results.md).

## Package provenance

Packaged December 12, 2026 against application commit `5e67954`. The product brief PDF and presentation PDF were updated from files supplied by the user on December 12; the brief Markdown and appendix remain earlier local drafts; application code and experimental records were not changed by this packaging task. The original documents remain in the author's local `docs/` directory. Update the copies in this directory when finalizing the submission.
