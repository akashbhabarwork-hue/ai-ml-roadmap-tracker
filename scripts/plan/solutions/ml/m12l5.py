"""Self-introduction, cheat sheet and the re-solve list

Approach:
60-second introduction outline (say it, time it, cut to 60 s): current role and company in one sentence; the two projects that best match the job (plate detection on Android with its latency and accuracy numbers; the floor-plan or car-damage pipeline with its result); what you own end to end (data, training, deployment, monitoring); why this move (bigger scale, production ML systems, a team to learn from); one sentence linking you to their stack.

Cheat sheet (one page):
- Metrics: precision, recall, F1, PR-AUC for rare positives, ROC-AUC, calibration (Brier, reliability), mAP50 and mAP50-95, NDCG, recall@k.
- Bias-variance, regularisation, cross-validation, leakage and point-in-time joins.
- Deep learning: backprop, Adam, batch norm vs layer norm, attention formula softmax(QKᵀ/√d)V, fine-tuning vs feature extraction.
- Deployment: ONNX/TFLite parity, quantization (FP16, INT8, calibration, QAT), pruning, distillation, dynamic batching, p95 latency.
- MLOps: experiment tracking, data versioning, CI eval gate, canary and shadow, drift (PSI > 0.2, KS), feedback loop.
- System design: 8-step framework, back-of-the-envelope (QPS, storage, GPUs), batch vs online vs edge, three-stage recommender, LambdaMART, fraud cost threshold, CTR recalibration p/(p + (1−p)/w), A/B power and peeking.
- Wrap-up script and the trade-off triangle: accuracy, latency, size.

Ten hardest problems to re-solve (from this plan's DSA path), with the pattern:
1. Median of Two Sorted Arrays: binary search on the partition.
2. Trapping Rain Water: two pointers with running max.
3. Minimum Window Substring: sliding window with counts.
4. Merge k Sorted Lists: min-heap.
5. Word Ladder: BFS on implicit graph.
6. Alien Dictionary or Course Schedule II: topological sort.
7. Reconstruct Itinerary: Hierholzer's algorithm (Eulerian path).
8. Swim in Rising Water: Dijkstra or binary search plus BFS.
9. Burst Balloons: interval DP.
10. Regular Expression Matching: 2-D DP.
Swap in the ones you personally found hardest; your history in the app shows which you marked difficult.
"""
