"""Document AI and identity verification pipeline

Approach:
Pipeline, stage by stage (model or tool; key metric; threshold trade-off; on failure):
1. Capture quality check on the phone (blur via Laplacian variance, glare, document fully in frame, a small classifier); retake rate and pass rate; strict means more retakes and drop-off, loose means bad images downstream; ask for a retake with a specific reason ("glare on the photo").
2. Document detection and classification (YOLO or a classifier for document type and country); type accuracy; a wrong type routes to the wrong parser; on low confidence ask the user to pick the type, then send to review.
3. OCR and field extraction (PaddleOCR or a cloud OCR, then a layout model such as LayoutLM, plus the MRZ checksum); character error rate and field-level exact match; low confidence on a key field sends the case to review instead of guessing; failed MRZ checksum is a hard flag.
4. Document authenticity (classifier for screen recapture, print and photocopy, font and template checks, tampering detection); fraud recall at a fixed false-positive rate; a high threshold catches more fraud and rejects more honest users; suspicious cases go to review, never auto-reject on one weak signal.
5. Liveness on the selfie (passive liveness model, optional active challenge); attack presentation classification error rate (APCER) vs bona fide rejection rate (BPCER); stricter means more genuine users fail; allow one retry, then review.
6. Face match (face embedding model such as ArcFace, cosine similarity between document photo and selfie); false accept rate (FAR) vs false reject rate (FRR) at the chosen threshold, measured per age group and skin tone; set the threshold for a very low FAR, and send the band just below it to review rather than rejecting.
7. Decision engine (rules plus scores); auto-approval rate, fraud caught, time to decision; approve, review or reject, always with a logged reason; if any model service is down, queue the case for review instead of approving.

Five fields to log for every decision (enough for an audit, no more personal data than needed):
1. Case ID and timestamp (not the person's name or document number; those stay in the encrypted case record with its retention limit).
2. Model and rules version for every stage.
3. Each stage's score and the threshold in force at that moment.
4. The decision and the machine-readable reason code (for example FACE_MATCH_LOW).
5. Reviewer ID and the reviewer's decision, if a human was involved.
"""
