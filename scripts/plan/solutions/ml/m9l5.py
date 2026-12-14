"""Batch, online or streaming; edge or cloud

Approach:
1. Weekly "likely to churn" emails: batch, cloud. A scheduled job scores every customer once a week and writes a list for the email tool; nobody waits for a prediction, so online serving would add cost and nothing else.
2. Damage assessment when a user uploads car photos in an insurance app: online, cloud, with light edge checks. The user waits for a result, so it's a request-response service; the phone only checks image quality and framing before upload, because the heavy model, the audit trail and fraud checks belong on the server.
3. Plate reading at 500 toll lanes: hybrid streaming, edge plus cloud. Each lane must decide in milliseconds and keep working when the network is down, so detection and a first OCR read run on an edge box per plaza; the cloud handles verification, billing, evidence storage, analytics and model updates.

Edge-to-cloud data flow for (3):
camera → edge box (frame trigger from the lane sensor → detect plate → crop → OCR → confidence) → local queue (plate read, crop, timestamp, lane, model version) → cloud ingest (message queue) → verification service (second OCR model on low-confidence reads, human review below a threshold) → billing and evidence store; models flow the other way: cloud registry → staged over-the-air rollout to edge boxes.

When the network is down:
- The lane keeps working: the edge box decides locally, opens the barrier, and stores reads and crops in a local queue on disk (sized for at least 48 hours).
- When the connection returns, the queue uploads in order with idempotent IDs, so retries don't double-bill.
- No model update can be pulled, so the box keeps the last good model; config changes wait.
- Low-confidence reads that would normally go to the cloud are stored for later verification instead of blocking traffic.
- The box raises a local alarm and the cloud alerts on "no heartbeat" from that plaza.
"""
