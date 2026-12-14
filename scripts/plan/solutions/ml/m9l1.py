"""ML system design framework and steps 1 to 3 for car-damage detection at a rental counter

Approach:
The eight steps from memory (with rough minutes in a 45-minute round): 1. clarify requirements (5), 2. frame it as an ML problem (3), 3. metrics: offline, online and guardrails (4), 4. data: sources, labels, splits, leakage, privacy (8), 5. features and model, baseline first (8), 6. serving architecture and latency budget (8), 7. evaluation, deployment and monitoring (5), 8. wrap-up: bottlenecks, failure modes, what next (4).

Prompt: flag damaged cars from photos taken at a rental return counter.

Step 1: ten clarifying questions, with the answer I'd assume:
1. Who uses the result? Counter staff, who decide whether to open a damage claim. (A human stays in the loop.)
2. What counts as damage? Scratches, dents, cracks, broken lights and glass; not dirt or reflections.
3. Is it compared with the pickup photos? Yes, pickup photos exist, so the real task is "new damage since pickup".
4. How are photos taken? Staff with a tablet, guided to 8 fixed angles, daylight and covered garage.
5. Volume? About 50 branches, 200 returns each per day, so roughly 10,000 returns and 80,000 photos a day.
6. Latency? A decision while the customer waits: under 10 s for all 8 photos.
7. What does a mistake cost? A missed damage costs the repair (₹5,000 to ₹50,000); a false flag costs staff time and an annoyed customer.
8. Labels available? Past claims with repair invoices, about 20,000, plus pickup and return photo pairs.
9. Privacy? Photos may show faces and plates of other cars; blur them, keep 1 year for disputes.
10. Must it explain itself? Yes: show the box or mask on the photo so staff and customers can see the evidence.

Step 2: ML framing. Per photo, detect or segment damage regions (instance segmentation with classes scratch, dent, crack, broken part). Then align each return photo with its pickup photo of the same angle and report only regions not present at pickup. Output per car: "new damage likely" with the evidence regions, or "no new damage", plus an "image quality too low, retake" path.

Step 3: metrics.
- Offline: per-class mask or box AP on a golden test set; car-level recall of new damage (most important, target ≥ 95%) and precision (target ≥ 80% so staff trust it); recall by slice (small scratches, dark colours, garage lighting).
- Online: share of returns flagged, share of flags confirmed by staff, damage found later at service that the system missed (the missed-damage rate), time added at the counter.
- Guardrails: p95 latency under 10 s, retake rate under 10%, customer disputes per 1,000 returns not rising, no difference in false flags between branches.
"""
