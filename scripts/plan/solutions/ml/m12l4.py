"""Cost, trade-offs, SLOs and failures for the parking-enforcement design

Approach:
Monthly cost estimate (assumptions in brackets; replace with real quotes):
- Edge hardware: 200 cameras with 50 edge boxes [₹40,000 each, 3-year life] ≈ ₹56,000 a month, plus power and connectivity [₹1,500 per box] ≈ ₹75,000.
- Cloud GPU for verification OCR and analytics: 1 GPU instance [₹60,000 a month] + 1 standby [spot, ₹20,000].
- Storage: about 500,000 violation crops a month [100 KB each with evidence frame] ≈ 50 GB a month, kept 1 year ≈ 600 GB [₹2 per GB-month] ≈ ₹1,200; logs and metadata ≈ ₹5,000.
- Bandwidth: crops and events only, about 60 GB a month ≈ ₹6,000.
- Labelling: 2,000 reviewed images a month for retraining [₹5 each] ≈ ₹10,000, plus human review of disputed fines [2 reviewers] ≈ ₹80,000.
- Total ≈ ₹3.1 lakh a month, about ₹0.6 per processed violation. Human review is the largest single line, which is why review volume matters more than GPU cost.

Three trade-off decisions:
1. Detection on the edge, verification in the cloud (rejected: send full video to the cloud), because bandwidth and privacy costs would be about 50× higher and the system must work offline.
2. Precision over recall on issued fines: every fine needs OCR confidence above a high threshold or a human check (rejected: auto-issuing at a balanced threshold), because a wrong fine costs trust and dispute handling far more than a missed one.
3. Weekly retraining with an eval gate (rejected: continual online learning), because labels arrive slowly and a gated weekly cycle is easier to audit.

SLOs: 99.5% of violations reach a decision (fine issued or sent to review) within 5 minutes; edge boxes available 99.5% of the time per month; precision of issued fines ≥ 99.5% measured on audited samples; the evidence for any fine retrievable within 2 seconds for 99% of requests.

Failure table (component; failure; detection; fallback):
- Camera; blacked out, moved or blurred; scene-embedding drift and blur metric per camera; alert maintenance, mark that location as not enforced.
- Edge box; crash or power loss; missing heartbeat for 2 minutes; watchdog restart, then site visit; no fines from that site meanwhile.
- Network; uplink down; upload queue growing; buffer events on disk for 48 hours, upload in order with idempotent IDs.
- Detector; accuracy drop (new plate style, weather); drift monitors and audited precision; roll back to the previous model, raise the human-review share.
- Cloud OCR service; down or slow; error rate and p95 alerts; queue cases, issue nothing until verified.
- Fine-issuing database; unavailable; health checks; hold decisions in the queue, retry with backoff.

Wrap-up script: "The main risks are wrong fines and silent camera failures; I'd monitor audited precision and per-camera health. With more time I'd improve night-time recall with targeted data collection. If scale grew 10×, the first bottleneck would be human review of disputes, and I'd address it with better confidence thresholds and an appeal triage model."
"""
