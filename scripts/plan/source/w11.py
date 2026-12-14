from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 11: ML system design III, classic case studies",
    "summary": "Work through the case studies interviewers ask most: recommendation, search ranking, fraud detection, real-time video analytics and ads click prediction. Each lesson walks the framework end to end so you build a library of reusable patterns.",
    "lessons": [
        lesson(
            "Case study: a recommendation system",
            ["Design candidate generation, ranking and re-ranking for recommendations", "Handle cold start and feedback loops", "Choose metrics for recommenders"],
            """
**Prompt**: "Recommend videos on a home feed."

**Clarify**: users and items (say 100M users, 10M videos), goal (watch time, satisfaction, not just clicks), latency (~200 ms), freshness of new uploads.

**Metrics**: offline **recall@k** for retrieval, **NDCG** / AUC for ranking; online **watch time, retention, satisfaction surveys**; guardrails for diversity, creator fairness, and harmful-content rates. Optimising raw clicks invites clickbait.

**Data**: impressions, clicks, watch time, likes, skips, searches; labels like "watched > 50%". Note **position bias**: items shown higher get more clicks regardless of quality; log position and correct for it.

**Architecture**
1. **Candidate generation** (~1,000 items): two-tower embeddings + ANN, plus "more from subscribed channels", trending, and collaborative filtering (users who watched X watched Y).
2. **Ranking** (~1,000 → 100): a model with rich user, item and context features predicting multiple objectives (click, watch time, like); combine them into one score with tuned weights.
3. **Re-ranking**: diversity, freshness, business rules, removing already-watched or unsafe items.

**Cold start**: new users get popular and onboarding-based items; new items use content embeddings (title, thumbnail, audio) and a small exploration budget.

**Feedback loops**: the system trains on what it showed, narrowing over time. Add **exploration** (show some random or uncertain items) and log propensities.

**Serving**: user embeddings updated in near real time from recent activity; item embeddings batch-updated and streamed for new items; features from a feature store.
""",
            ["Retrieve ~1,000, rank ~100, re-rank for diversity and rules", "Optimise long-term value, not raw clicks", "Correct for position bias; add exploration", "Cold start: popularity for new users, content embeddings for new items"],
            [res("Google: Recommendation systems course", "https://developers.google.com/machine-learning/recommendation", "course"), res("Deep Neural Networks for YouTube Recommendations (paper)", "https://research.google/pubs/deep-neural-networks-for-youtube-recommendations/", "article")],
            """
Write a two-page design for "recommend accessories to car owners in a dealership app". Include your clarifying questions, metrics, the three-stage architecture with item counts at each stage, two cold-start strategies, how you'd handle position bias, and one diagram.
""",
            [
                q("What is position bias?", ["Items with long titles rank lower", "Items shown higher get more engagement regardless of relevance", "A bias in the model weights", "A GPU issue"], 1, "Training on raw clicks confuses position with quality."),
                q("A brand-new video has no interactions. How can it be recommended?", ["It can't", "Use content embeddings and a small exploration budget", "Wait a month", "Only via search"], 1, "Content features and exploration solve item cold start."),
                q("Why not optimise only click-through rate?", ["Clicks are hard to log", "It rewards clickbait; long-term satisfaction and watch time matter more", "CTR is always 0", "Ranking models can't predict clicks"], 1, "Proxy metrics can diverge from real user value."),
            ],
            [card("Three stages of a recommender", "Candidate generation (fast, broad), ranking (rich features, multi-objective), re-ranking (diversity, freshness, rules)."), card("Recommender metrics", "Offline: recall@k, NDCG, AUC. Online: watch time, retention, satisfaction. Guardrails: diversity, safety."), card("How to fight recommender feedback loops", "Exploration traffic, logging propensities, correcting for position bias.")],
        ),
        lesson(
            "Case study: search ranking",
            ["Design a search system with retrieval and learning to rank", "Explain pointwise, pairwise and listwise ranking", "Evaluate with NDCG and online metrics"],
            """
**Prompt**: "Design search for a used-car marketplace."

**Clarify**: catalogue size (say 5M listings), query types (make/model, free text, filters like price and city), latency (< 300 ms), languages and spelling errors.

**Pipeline**
1. **Query understanding**: spelling correction, synonyms ("swift dzire" = "dzire"), entity extraction (brand, model, year, city), intent.
2. **Retrieval**: inverted index with BM25 on structured fields plus **semantic retrieval** with embeddings for vague queries ("family car under 8 lakh"), hard filters applied efficiently.
3. **Ranking** with **learning to rank** over ~500 candidates using features: text match scores, embedding similarity, listing quality (photos, price vs market), freshness, seller reputation, personalisation, and click history.
4. **Re-ranking**: diversity (not ten identical cars), promoted listings with clear rules, de-duplication.

**Learning to rank**
- **Pointwise**: predict relevance of each item independently (regression or classification).
- **Pairwise**: learn which of two items should rank higher (RankNet, LambdaMART in LightGBM/XGBoost).
- **Listwise**: optimise a metric over the whole list (LambdaRank, ListNet).
LambdaMART with gradient-boosted trees is a strong, common production choice.

**Labels**: human relevance judgements for a golden set, plus clicks, contacts and purchases (debiased for position).

**Metrics**: offline **NDCG@10**, MRR, recall; online click-through on results, contact-the-seller rate, **zero-result rate**, query abandonment, latency.
""",
            ["Query understanding, retrieval, learning to rank, re-ranking", "Hybrid retrieval: BM25 + embeddings + filters", "Pointwise vs pairwise vs listwise; LambdaMART is a strong default", "NDCG@10, MRR, zero-result rate, abandonment"],
            [res("Learning to rank (Wikipedia)", "https://en.wikipedia.org/wiki/Learning_to_rank"), res("Discounted cumulative gain, NDCG (Wikipedia)", "https://en.wikipedia.org/wiki/Discounted_cumulative_gain")],
            """
Compute NDCG@5 by hand for a ranked list with relevance grades [3, 2, 3, 0, 1] versus the ideal ordering, then verify with `sklearn.metrics.ndcg_score`. Then train a tiny LightGBM `LGBMRanker` (objective lambdarank) on a toy dataset you generate with query groups, and report NDCG@5 on a held-out set of queries.
""",
            [
                q("LambdaMART is an example of:", ["Pointwise ranking", "Pairwise/listwise learning to rank with boosted trees", "A retrieval index", "A tokenizer"], 1, "It uses gradients derived from ranking metrics with gradient-boosted trees."),
                q("Why add embedding retrieval to BM25 for search?", ["It's cheaper", "To match vague or paraphrased queries that share few exact words", "To remove filters", "BM25 can't handle numbers"], 1, "Semantic retrieval catches meaning; BM25 catches exact terms."),
                q("Which metric rewards putting highly relevant results at the top?", ["Accuracy", "NDCG", "Recall@1000", "Log loss only"], 1, "NDCG discounts gains by position."),
            ],
            [card("Pointwise vs pairwise vs listwise", "Pointwise: score each item alone. Pairwise: learn which of two ranks higher. Listwise: optimise the whole list's metric."), card("Search online metrics", "Result CTR, conversion (contact, purchase), zero-result rate, abandonment, latency."), card("Parts of query understanding", "Spelling correction, synonyms, entity extraction, intent classification.")],
        ),
        lesson(
            "Case study: fraud detection",
            ["Design a real-time fraud scoring system", "Handle extreme imbalance, delayed labels and adversaries", "Balance automatic decisions and human review"],
            """
**Prompt**: "Detect fraudulent card transactions in real time."

**Clarify**: transactions per second (say 5,000 peak), decision latency (< 100 ms inside the payment flow), actions (approve, decline, step-up verification, review), cost of a missed fraud vs a wrongly declined good customer.

**Metrics**: offline **PR-AUC** and **recall at a fixed false-positive rate**; online fraud losses (₹), false-decline rate, review-queue load, customer complaints. Thresholds come from **expected cost**: decline when P(fraud) × amount × loss > cost of a false decline.

**Data and labels**: labels come from chargebacks and investigations, **weeks later** (delayed labels), and are noisy. Fraud is ~0.1% of transactions. Train on a time-based split; evaluate on a later period.

**Features** (the heart of it): velocity features (transactions in the last 5 min / 1 hour / 1 day per card, device, IP, merchant), amount vs the user's usual, new device or location, merchant risk, graph features (shared devices or cards across accounts). Real-time aggregates come from a streaming pipeline into an online feature store.

**Models**: rules (fast, explainable, for known patterns) + gradient-boosted trees as the main model + optional graph models for rings. Use class weights and threshold tuning rather than heavy oversampling.

**Adversaries adapt**: fraud patterns change quickly when blocked, so monitor drift closely, retrain often, keep rules for quick response, and hold out some random review traffic to discover new patterns.

**Human review**: send the uncertain middle band to analysts; their decisions become fast labels.
""",
            ["Decide by expected cost, not 0.5", "Delayed, noisy labels; time-based splits", "Velocity and graph features from streaming aggregates", "Rules + boosted trees + human review; adversaries adapt"],
            [res("Fraud detection handbook (ULB, free online book)", "https://fraud-detection-handbook.github.io/fraud-detection-handbook/Foreword.html", "book"), res("scikit-learn: Tuning the decision threshold", "https://scikit-learn.org/stable/modules/classification_threshold.html", "docs")],
            """
Using a public credit-card fraud dataset (or `make_classification` with 0.2% positives and a fake amount column), train HistGradientBoosting with a time-based split. Choose the threshold that minimises expected cost where a missed fraud costs the transaction amount and a false decline costs ₹200. Compare total cost against threshold 0.5.
""",
            [
                q("Why use a time-based split for fraud?", ["It's faster", "Fraud patterns change over time, and future data must not leak into training", "Random splits are illegal", "To balance classes"], 1, "It simulates deploying on future transactions."),
                q("What's a velocity feature?", ["Model training speed", "Counts or sums of activity in a recent time window, e.g. transactions per card in the last hour", "Network bandwidth", "Embedding size"], 1, "Bursts of activity are strong fraud signals."),
                q("How should the decline threshold be chosen?", ["Always 0.5", "By the expected cost of missed fraud vs false declines", "By accuracy", "Randomly"], 1, "Costs are asymmetric and depend on amount."),
            ],
            [card("Why are fraud labels hard?", "Delayed (chargebacks take weeks), noisy, extremely rare, and adversaries change behaviour."), card("Fraud system components", "Streaming features into online store, rules engine, boosted-tree model, cost-based thresholds, human review queue, fast retraining."), card("Expected-cost threshold rule", "Decline if P(fraud) × loss_if_fraud > cost_of_false_decline × (1 − P(fraud)).")],
        ),
        lesson(
            "Case study: real-time video analytics at scale",
            ["Design a multi-camera detection and tracking system", "Split work between edge and cloud", "Control cost with sampling, cascades and event triggers"],
            """
**Prompt**: "Count vehicles and detect incidents across 5,000 traffic cameras." This is your home ground; aim to sound like an expert.

**Clarify**: events needed (counts per lane, stalled vehicles, wrong-way driving, crashes), latency (alerts within 10 s), camera specs, existing edge hardware, retention and privacy rules.

**Per-camera pipeline**: decode → (optional) frame sampling → detection (YOLO-family) → **multi-object tracking** (ByteTrack, DeepSORT: link detections across frames with motion prediction and appearance) → event logic (line crossing for counts, zones, speed from homography calibration) → events and metadata out.

**Edge vs cloud**: run decode, detection and tracking **at the edge** (Jetson-class boxes, smart cameras) and send **events, counts and short clips**, not full video; bandwidth drops by 100× or more. The cloud aggregates events, runs heavier verification on clips (incident classifier), stores evidence and serves dashboards.

**Throughput tricks**: hardware video decode; process every Nth frame when nothing moves (motion gating); batch frames from several streams per GPU; TensorRT INT8; a cascade where a light model screens frames and a heavy model checks candidate incidents.

**Reliability and ops**: health heartbeats per camera, detect camera failures (black frames, blur, moved camera via scene embedding drift), OTA model updates in waves with rollback, and per-camera calibration data.

**Metrics**: detection mAP and tracking metrics (**MOTA**, **IDF1**, ID switches), count accuracy against manual counts, alert precision and time-to-alert, cost per camera per month.
""",
            ["Decode, detect, track, event logic per camera", "Edge does detection and tracking; send events and clips", "Motion gating, batching across streams, cascades, INT8", "Tracking metrics MOTA and IDF1; monitor camera health"],
            [res("Ultralytics: Multi-object tracking", "https://docs.ultralytics.com/modes/track/", "docs"), res("NVIDIA DeepStream SDK documentation", "https://docs.nvidia.com/metropolis/deepstream/dev-guide/index.html", "docs")],
            """
Run Ultralytics tracking (`model.track(source=video, tracker="bytetrack.yaml")`) on a public traffic video. Add a counting line and count vehicles crossing it per direction. Measure FPS with every frame vs every third frame, and note how counts change. Sketch the edge box's software pipeline and what it sends to the cloud per minute.
""",
            [
                q("What does multi-object tracking add on top of detection?", ["Higher mAP", "Consistent identities for objects across frames", "Image classification", "Compression"], 1, "Tracking links detections over time, enabling counts and trajectories."),
                q("Best way to cut bandwidth from 5,000 cameras?", ["Stream full 4K video to the cloud", "Process at the edge and send events, counts and short clips", "Lower the frame rate to 1 per hour", "Use a bigger cloud GPU"], 1, "Edge processing sends compact results."),
                q("Which metric captures identity consistency in tracking?", ["mAP", "IDF1 (and ID switches)", "BLEU", "PSI"], 1, "IDF1 measures how well identities are preserved over time."),
            ],
            [card("Video analytics pipeline", "Decode, sample/motion-gate, detect, track (ByteTrack/DeepSORT), event logic, send events/clips."), card("Tracking metrics", "MOTA (overall errors), IDF1 (identity consistency), ID switches."), card("How to detect a broken or moved camera", "Heartbeats, black/blurred frame checks, drift in scene embeddings or background statistics.")],
        ),
        lesson(
            "Case study: ads click-through prediction",
            ["Design a high-QPS CTR prediction system", "Explain why calibration matters in ads", "Handle sparse features and freshness"],
            """
**Prompt**: "Predict the probability a user clicks an ad."

**Why it's special**: ad auctions rank by **bid × predicted CTR**, so predictions must be **calibrated probabilities**, not just good rankings; a 10% overestimate directly costs money. Traffic is huge (hundreds of thousands of QPS) and latency budgets are tiny (~10 to 50 ms for scoring hundreds of ads).

**Metrics**: offline **log loss** (sensitive to calibration) and AUC, plus **calibration ratio** (predicted clicks ÷ actual clicks ≈ 1.0); online revenue, CTR, advertiser ROI, user experience guardrails (ad load, hides).

**Features**: very high-cardinality **sparse categorical** features (user id, ad id, publisher, query terms) handled with **hashing** and **embeddings**, plus feature crosses (user segment × ad category). Models: logistic regression with crosses (classic), factorisation machines, and deep models like **DLRM**, Wide & Deep, DCN that combine embeddings with cross layers.

**Freshness**: user interest and ad performance change by the hour, so models update **continuously or several times a day** (online learning or frequent warm-started retrains), with streaming features.

**Sampling**: clicks are rare (~1%), so **negative downsampling** is common for training; then **recalibrate** predictions back (p' = p / (p + (1 − p)/w) for sampling rate w).

**Serving**: a candidate ad set from targeting and retrieval, a cheap model to prune, a heavy model to score the top few hundred, then the auction.
""",
            ["Auctions rank by bid × pCTR, so calibration is essential", "Log loss and calibration ratio, not just AUC", "Sparse features via hashing and embeddings; DLRM, DCN, Wide & Deep", "Negative downsampling needs recalibration; update models frequently"],
            [res("Practical Lessons from Predicting Clicks on Ads at Facebook (paper)", "https://research.facebook.com/publications/practical-lessons-from-predicting-clicks-on-ads-at-facebook/", "article"), res("Wide & Deep Learning for Recommender Systems (arXiv)", "https://arxiv.org/abs/1606.07792", "article")],
            """
Generate a toy click dataset (1% positives) with a few high-cardinality categorical features. Train logistic regression with `FeatureHasher` features (a) on all data and (b) on data with negatives downsampled to 10%. Show that (b) over-predicts CTR, then apply the recalibration formula and check that the calibration ratio returns close to 1.0 and log loss improves.
""",
            [
                q("Why is calibration crucial for ads CTR models?", ["It improves AUC", "Auction prices use predicted CTR directly, so biased probabilities cost money", "It's required by GPUs", "It reduces latency"], 1, "Ranking is bid × pCTR, and charges depend on it."),
                q("After downsampling negatives for training, the model's predicted CTR will be:", ["Too low", "Too high, so it must be recalibrated", "Unchanged", "Exactly right"], 1, "The model saw more positives than reality."),
                q("How are features like ad_id with millions of values usually handled?", ["One-hot into a dense matrix", "Hashing and learned embeddings", "Dropped", "Converted to floats by id number"], 1, "Hashing bounds memory; embeddings learn representations."),
            ],
            [card("Offline metrics for CTR models", "Log loss, AUC, calibration ratio (predicted/actual clicks)."), card("Negative downsampling recalibration", "p' = p / (p + (1 − p) / w), where w is the negative sampling rate."), card("Deep CTR model families", "Wide & Deep, DCN, DLRM, factorisation machines: embeddings for sparse features plus explicit feature crosses.")],
        ),
        mock(
            "Interview practice: case study speed rounds",
            "Speed rounds: 15 minutes per prompt, following the framework. Record two of them and check you covered metrics, data, architecture and monitoring.",
            [
                "Design a 'people also bought' recommender for a car accessories store.",
                "Design search for a used-car marketplace.",
                "Design real-time fraud detection for UPI payments.",
                "Design a system that counts vehicles and detects stalled cars across a city's traffic cameras.",
                "Design CTR prediction for ads in a news app.",
            ],
            [
                card("Q: 'People also bought' recommender?", "Co-purchase candidates (item-item collaborative filtering) plus content similarity for cold items; rank with purchase-probability model using item, user and context features; re-rank for diversity and stock; offline recall@k/NDCG, online add-to-cart and revenue per session."),
                card("Q: Used-car search?", "Query understanding (spell, synonyms, entities), hybrid retrieval BM25 + embeddings with filters, LambdaMART ranking with match, quality, price-vs-market and freshness features, re-rank for diversity; NDCG@10 offline, contact rate and zero-result rate online."),
                card("Q: UPI fraud?", "< 100 ms in the payment flow; streaming velocity and device/graph features into an online store; rules plus boosted trees; cost-based thresholds; step-up verification for the uncertain band; delayed labels from complaints; time-based evaluation; frequent retraining."),
                card("Q: City traffic cameras?", "Edge decode, detect, track (ByteTrack), line-crossing counts and stalled-vehicle logic; send events and clips; cloud verification and dashboards; motion gating and INT8 for cost; MOTA/IDF1, count accuracy, alert precision and time-to-alert; camera health monitoring."),
                card("Q: Ads CTR?", "Candidate ads from targeting, cheap pre-ranker, heavy DCN/DLRM ranker; sparse features hashed and embedded; calibrated outputs for bid × pCTR auction; log loss and calibration ratio; negative downsampling with recalibration; frequent retraining with streaming features."),
            ],
            [
                q("In almost every case study, which stage pattern recurs?", ["Train-only", "Cheap broad retrieval, then rich ranking, then rule-based re-ranking", "Single model end to end always", "Rules only"], 1, "Two- or three-stage funnels appear in recommendation, search and ads."),
                q("Which case study needs calibrated probabilities most?", ["Image classification demo", "Ads CTR prediction", "Vehicle counting", "Spell correction"], 1, "Auction economics depend on calibrated pCTR."),
                q("Which is a strong online metric for search quality?", ["Training loss", "Zero-result rate and conversion from results", "Model size", "Index build time"], 1, "They reflect real user success."),
            ],
            [yt("ML system design case study walkthroughs (video search)", "ml system design case study recommendation fraud interview")],
        ),
    ],
    "project": {
        "title": "Design exercise: recommendation or fraud system, full write-up",
        "brief": "Pick the case study you found hardest this week (recommendation or fraud) and produce an interview-grade design doc with diagrams, numbers and trade-offs. Then present it under time pressure.",
        "steps": [
            "Write requirements and estimates (QPS, data volume, latency budget, storage) with stated assumptions.",
            "Define offline, online and guardrail metrics, and how labels are obtained and debiased.",
            "Draw the full architecture: data and feature pipelines, retrieval, ranking, serving, feedback loop.",
            "List the top five failure modes (cold start, drift, adversaries, skew, outages) and your mitigation for each.",
            "Write the experiment plan for launching v2 of the model.",
            "Present it in 35 minutes with the Focus timer, recorded; note where you ran out of time and tighten those parts.",
        ],
    },
}
