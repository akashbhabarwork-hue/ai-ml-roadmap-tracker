from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 9: ML system design I, fundamentals",
    "summary": "Learn the ML system design interview framework and the building blocks every design uses: requirements and metrics, data collection and labelling, features and feature stores, and choosing batch vs online inference. The weekend exercise designs a city-scale plate recognition system.",
    "lessons": [
        lesson(
            "The ML system design interview framework",
            ["Run a 45-minute design interview with a clear structure", "Ask the clarifying questions that shape the design", "Keep time and communicate trade-offs"],
            """
ML system design interviews are open-ended on purpose. They score **structure, judgement and communication**, not one right answer. Use the same skeleton every time and say it out loud:

1. **Clarify requirements (5 min)**: who are the users, what decision does the model make, scale (requests per second, data volume), latency budget, online or batch, edge or cloud, privacy and fairness constraints. Write the numbers down.
2. **Frame the ML problem (3 min)**: input, output, task type (classification, ranking, detection), and whether ML is needed at all; a rule may be enough for v1.
3. **Metrics (5 min)**: an **offline** metric (PR-AUC, mAP, NDCG) and an **online/business** metric (fines issued correctly, click-through, fraud losses), plus guardrails (latency, cost).
4. **Data (7 min)**: sources, labels (and how you'd get them), volume, imbalance, leakage risks, privacy.
5. **Features and model (8 min)**: a simple baseline first, then the stronger model and why.
6. **Serving architecture (8 min)**: a box diagram of the request path and the training pipeline; latency budget per component.
7. **Evaluation, deployment and monitoring (5 min)**: offline eval, A/B or canary, drift, feedback loop, retraining.
8. **Wrap up (4 min)**: bottlenecks, failure modes, what you'd do with more time.

Habits: drive the conversation, check in ("Should I go deeper on serving or on data?"), state assumptions, and always give a **trade-off** with each choice.
""",
            ["Clarify, frame, metrics, data, model, serving, monitoring, wrap-up", "Write requirements as numbers", "Offline metric + online metric + guardrails", "Baseline first; trade-off with every choice"],
            [res("Huyen Chip: ML interviews book (system design)", "https://huyenchip.com/ml-interviews-book/", "book"), res("Google: Rules of Machine Learning", "https://developers.google.com/machine-learning/guides/rules-of-ml", "article")],
            """
Write the eight-step framework on one page from memory. Then take the prompt "Design a system that flags damaged cars from photos taken at a rental return counter" and spend 20 minutes writing only steps 1 to 3: ten clarifying questions with assumed answers, the ML framing, and offline, online and guardrail metrics.
""",
            [
                q("First thing to do when given an ML design prompt?", ["Pick a model", "Clarify requirements and constraints", "Draw the database schema", "Write code"], 1, "Requirements drive every later choice."),
                q("Which pair is offline vs online metric?", ["Latency vs throughput", "mAP vs rate of correctly issued parking fines", "Loss vs accuracy", "Recall vs precision"], 1, "Offline metrics are computed on held-out data; online metrics measure real outcomes."),
                q("Why propose a simple baseline first?", ["Interviewers require it", "It sets a reference, ships fast and may be good enough", "It's always better", "It avoids monitoring"], 1, "Baselines show judgement and give a yardstick."),
            ],
            [card("Eight steps of an ML design interview", "Clarify, frame, metrics, data, features/model, serving, eval/deploy/monitor, wrap-up."), card("Three kinds of metrics to name", "Offline model metric, online business metric, guardrails (latency, cost, fairness)."), card("Good check-in phrase", "'Should I go deeper on data, modelling or serving?'")],
        ),
        lesson(
            "Requirements, metrics and back-of-the-envelope estimates",
            ["Turn vague goals into measurable requirements", "Estimate QPS, storage and compute", "Set a latency budget across components"],
            """
Interviewers expect quick estimates. Round numbers aggressively and say your assumptions.

**Traffic**: 10 million requests per day ÷ ~100k seconds per day ≈ **100 QPS average**; peak is often 2 to 5× average, so plan for ~300 to 500 QPS.

**Storage**: 2,000 cameras × 1 frame per second × 100 KB per JPEG = 200 MB/s ≈ 17 TB/day. Clearly you don't store everything: store crops of detected plates (say 5 KB each) and sampled frames for retraining.

**Compute**: if one GPU serves 400 images/s at your batch size and peak is 2,000 images/s, you need ~5 GPUs plus headroom (say 7 to 8) and capacity in another zone.

**Latency budget**: for a 200 ms end-to-end target: network 30 ms, preprocessing 20 ms, detector 40 ms, OCR 40 ms, business logic and database 30 ms, buffer 40 ms. If one stage can't fit, you change the design (move detection to the edge, use a smaller model, cache).

**Turning goals into metrics**: "catch parking violations accurately" becomes "precision ≥ 99.5% on issued fines, recall ≥ 90% on visible plates, p95 latency < 2 s to a decision, cost < ₹X per 1,000 images". Also note **non-functional** requirements: availability (99.9%), privacy (retention limits, blurring faces), auditability (store evidence for disputes), fairness across regions or plate types.
""",
            ["~100k seconds per day; peak 2 to 5× average", "Estimate storage and decide what not to store", "Split a latency budget across stages", "Write precision, recall, latency and cost targets as numbers"],
            [res("Latency numbers every programmer should know (gist)", "https://gist.github.com/jboner/2841832", "article"), res("Google SRE book: Service level objectives", "https://sre.google/sre-book/service-level-objectives/", "book")],
            """
For "real-time plate recognition at all toll booths in a state" estimate: number of lanes (assume), vehicles per lane per hour, peak QPS, daily image storage if you keep only plate crops, GPUs needed if one GPU handles 300 images/s, and a 300 ms latency budget across five stages. Write each assumption next to its number.
""",
            [
                q("10 million requests a day is roughly what average QPS?", ["10", "100", "10,000", "1 million"], 1, "10M ÷ ~100k seconds ≈ 100 QPS."),
                q("Peak traffic is usually planned as:", ["Equal to average", "2 to 5× average", "0.5× average", "100× average always"], 1, "Traffic is bursty; plan headroom."),
                q("Your detector alone takes most of a 100 ms budget. Reasonable options?", ["Ignore it", "Smaller model, quantization, batching, or moving detection to the edge", "Add more logging", "Increase image resolution"], 1, "Change the design to fit the budget."),
            ],
            [card("Seconds per day for estimates", "About 100,000 (86,400)."), card("Example latency budget breakdown", "Network, preprocessing, model(s), business logic/DB, plus a buffer; each stage gets a number."), card("Non-functional requirements to mention", "Availability, privacy and retention, auditability, fairness, cost.")],
        ),
        lesson(
            "Data: collection, labelling and dataset design",
            ["Plan where training data and labels come from", "Choose labelling strategies including active learning", "Avoid leakage and bias in dataset design"],
            """
Most real ML systems are limited by data, so interviewers spend time here.

**Sources**: production logs, existing systems, public datasets, partners, synthetic data (rendered plates, copy-paste augmentation for scratches).

**Labels**
- **Explicit human labels**: in-house annotators or vendors. Write clear **guidelines** with edge-case examples, measure **inter-annotator agreement**, and audit a sample.
- **Implicit / natural labels** from user behaviour: a click, a dispute that overturned a fine, an operator correcting an OCR read. Cheap and plentiful but noisy and biased toward what the system showed.
- **Weak supervision**: heuristics or a bigger model generate labels (pseudo-labelling), then humans check a sample.
- **Active learning**: label the examples the model is least sure about or that are most diverse, so each labelling hour buys more accuracy.

**Dataset design**
- Split by **time** or **entity** (camera, location, vehicle) to mirror deployment and prevent leakage.
- Keep a **golden test set** that is carefully labelled, versioned and rarely changed.
- Track **slices**: night, rain, region, plate type; make sure each has enough examples.
- Class imbalance: sample sensibly but evaluate on the real distribution.
- **Privacy and consent**: what personal data (faces, plate numbers) you store, how long, who can access it, and how you anonymise.

**Feedback loops can bias data**: a model only sees outcomes for what it acted on, so add some exploration or random sampling for labelling.
""",
            ["Explicit, implicit, weak and active-learning labels", "Guidelines and inter-annotator agreement", "Split by time or entity; keep a golden test set", "Plan privacy, retention and slice coverage"],
            [res("Snorkel: weak supervision overview", "https://www.snorkel.org/blog/weak-supervision", "article"), res("Active learning (Wikipedia)", "https://en.wikipedia.org/wiki/Active_learning_(machine_learning)")],
            """
Design the data plan for your car-damage segmentation model as if starting fresh: sources, a one-page labelling guideline (what counts as a scratch vs a reflection, minimum size, polygon rules), how you'd measure agreement, an active-learning loop using model uncertainty, the split strategy and three slices you'd track.
""",
            [
                q("Which split best mirrors deployment for a model used on future data from new cameras?", ["Random split", "Split by time and by camera", "Split by image size", "No split"], 1, "It tests generalisation to what the model will actually face."),
                q("What is active learning?", ["Training with a high learning rate", "Choosing the most informative unlabelled examples to label next", "Labelling everything randomly", "Online gradient descent"], 1, "It spends labelling budget where the model is most uncertain."),
                q("Why measure inter-annotator agreement?", ["To pay annotators", "To check the labelling task and guidelines are clear and labels consistent", "To speed up training", "It's a legal requirement"], 1, "Low agreement means noisy labels and unclear definitions."),
            ],
            [card("Four ways to get labels", "Human annotation, implicit/natural labels from behaviour, weak supervision/pseudo-labels, active learning to prioritise."), card("What is a golden test set?", "A carefully labelled, versioned, rarely changed set used to compare models over time."), card("Feedback-loop bias", "The system only observes outcomes for what it acted on; add random sampling/exploration for unbiased labels.")],
        ),
        lesson(
            "Features, feature stores and training-serving skew",
            ["Design features for real-time and batch models", "Explain what a feature store does", "Prevent training-serving skew and point-in-time leakage"],
            """
For tabular and ranking systems (fraud, recommendations, ETA), features matter as much as the model.

**Feature types**: raw attributes, aggregates over windows ("transactions in the last 1 hour"), embeddings (user, item, image), cross features, context (time, device, location).

**Batch vs real-time features**: daily aggregates computed by a batch job (Spark, SQL) vs features updated within seconds from an event stream (Kafka + Flink or Spark Streaming). Fresh features improve fraud and recommendations but cost more to build and run.

**Feature store** (Feast, Tecton, Databricks, Vertex, SageMaker) provides:
- One **definition** of each feature, used for both training and serving.
- An **offline store** (warehouse or data lake) for building training sets, with **point-in-time correct** joins: each training row only sees feature values that existed at that row's timestamp, which prevents future leakage.
- An **online store** (Redis, DynamoDB, Bigtable) for low-latency lookups at inference.
- Feature sharing, versioning and monitoring.

**Training-serving skew**: the model sees different features in production than in training. Causes: two code paths (SQL for training, Java for serving), different time windows, missing values handled differently, stale online values. Fixes: one feature definition, log the features actually served and train on those logs, and compare distributions of training vs serving features.

For vision, the equivalent is pre-processing skew, the same problem you handled with Android parity checks.
""",
            ["Batch vs streaming features: freshness vs cost", "Feature store: one definition, offline + online stores", "Point-in-time joins prevent future leakage", "Training-serving skew: same code path, log served features"],
            [res("Feast documentation", "https://docs.feast.dev/", "docs"), res("Google Cloud: MLOps continuous delivery and automation pipelines", "https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning", "article")],
            """
For a card-fraud model, list 12 features in three groups: static (account age), batch aggregates (average spend over 30 days) and real-time (transactions in the last 10 minutes). For each, note the store (offline, online or both), freshness needed and one way it could leak or skew. Then draw how a training set is built with point-in-time joins.
""",
            [
                q("What problem do point-in-time correct joins solve?", ["Slow queries", "Using feature values from after the label time (future leakage)", "Duplicate rows", "Missing values"], 1, "Each example must only see what was known at that moment."),
                q("Your model is great offline but poor in production, and features are computed by separate SQL and Java code. Most likely cause?", ["Overfitting", "Training-serving skew", "Concept drift", "Low learning rate"], 1, "Two implementations of the same feature often differ subtly."),
                q("What does the online store in a feature store provide?", ["Training data", "Low-latency feature lookups at inference time", "Model weights", "Dashboards"], 1, "It serves the latest feature values quickly."),
            ],
            [card("What is training-serving skew?", "Differences between features (or preprocessing) at training and at serving, causing worse production performance."), card("Offline vs online feature store", "Offline: historical values for building training sets (point-in-time). Online: latest values for low-latency inference."), card("Best skew fix", "One feature definition for both paths, and train on logged served features.")],
        ),
        lesson(
            "Batch vs online inference, edge vs cloud",
            ["Choose batch, online or streaming inference", "Decide what runs on device vs in the cloud", "Design for latency, cost and availability"],
            """
**Batch (offline) inference**: run the model on a schedule over many inputs and store results (nightly recommendations, weekly churn scores). Cheap, simple, high throughput, but results are stale and you compute for items nobody asks about.

**Online (real-time) inference**: compute per request behind an API (fraud check at payment, damage assessment when the photo is uploaded). Fresh, but needs low latency, autoscaling and high availability.

**Streaming / near-real-time**: consume events from a stream and score within seconds (camera frames, clickstreams).

**Hybrid** is common: precompute heavy parts (embeddings, candidate lists) in batch, then do light online re-ranking with fresh context.

**Edge vs cloud**
| Edge (phone, camera, Jetson) | Cloud |
|---|---|
| Low latency, works offline | Bigger, more accurate models |
| Privacy: raw images stay local | Easy to update and monitor |
| Lower bandwidth and server cost | Centralised logging |
| Limited compute, many devices to update | Network latency and cost |

Typical split for plates: detect and crop **on the edge**, send only crops (or reads) to the cloud for OCR verification, evidence storage and analytics. Ship model updates over the air with versioning and a staged rollout, and fall back gracefully when offline.

Availability: replicate across zones, health checks, timeouts and a **fallback** (previous model, rules, or "send to human") when the model service is down.
""",
            ["Batch: cheap and stale; online: fresh and demanding", "Hybrid: precompute heavy parts, re-rank online", "Edge for latency, privacy, bandwidth; cloud for big models and control", "Always design a fallback path"],
            [res("Huyen Chip: Machine learning is going real-time", "https://huyenchip.com/2020/12/27/real-time-machine-learning.html", "article"), res("Google AI Edge overview", "https://ai.google.dev/edge", "docs")],
            """
For three systems, decide batch, online, streaming or hybrid, and edge vs cloud, with one-sentence reasons: (1) weekly "likely to churn" emails, (2) damage assessment when a user uploads car photos in an insurance app, (3) plate reading at 500 toll lanes. For (3), draw the edge-to-cloud data flow and list what happens when the network is down.
""",
            [
                q("Nightly product recommendations emailed to users are best served by:", ["Online inference", "Batch inference", "Edge inference", "Streaming only"], 1, "Results are needed once a day for known users."),
                q("Main advantages of running detection on the camera device?", ["Bigger models", "Lower latency, less bandwidth, raw images stay local", "Easier logging", "Unlimited compute"], 1, "Edge processing sends only what's needed."),
                q("What is a sensible fallback if the online model service is down?", ["Return a 500 forever", "Use a previous model, simple rules or route to human review", "Crash the app", "Retrain immediately"], 1, "Graceful degradation keeps the product working."),
            ],
            [card("Batch vs online inference", "Batch: scheduled, cheap, stale. Online: per request, fresh, needs low latency and high availability."), card("Hybrid serving pattern", "Precompute heavy parts in batch (embeddings, candidates); light online model re-ranks with fresh context."), card("Edge vs cloud split for plates", "Detect and crop on device; send crops to cloud for OCR verification, storage and analytics; OTA model updates with staged rollout.")],
        ),
        mock(
            "Interview practice: design fundamentals mock",
            "Practise the framework on short prompts. Time each one: 5 minutes of clarifying questions and metrics, out loud, before any architecture.",
            [
                "Design a system to detect parking violations from city CCTV. Start with your clarifying questions.",
                "What offline and online metrics would you use for a fraud detection system?",
                "Estimate the infrastructure for processing 1,000 camera streams at 2 frames per second.",
                "What is training-serving skew and how do you prevent it?",
                "When would you choose batch inference over online inference?",
                "How would you get labels for a new defect-detection product with no labelled data?",
            ],
            [
                card("Q: Clarifying questions for CCTV parking violations?", "Which violations; number of cameras, fps, resolution; latency to decision; edge compute available?; precision vs recall priority (fines need very high precision); human review step?; evidence and retention rules; privacy (faces); budget; existing systems."),
                card("Q: Fraud metrics?", "Offline: PR-AUC, recall at fixed precision / false-positive rate. Online: fraud losses prevented, false-decline rate, manual review load. Guardrails: latency at checkout, customer complaints."),
                card("Q: 1,000 streams at 2 fps?", "2,000 images/s. If one GPU does ~400 img/s at batch size, ~5 GPUs plus headroom (7 to 8) across zones; or detect on edge and send crops only. Storage: keep crops and sampled frames, not raw video."),
                card("Q: Training-serving skew?", "Features or preprocessing differ between training and serving. Prevent with one feature definition (feature store), shared preprocessing code, logging served features and training on them, and monitoring feature distributions."),
                card("Q: Batch vs online?", "Batch when predictions are needed on a schedule for a known set and staleness is acceptable (cheap, simple). Online when the input only exists at request time or freshness matters."),
                card("Q: Labels from scratch?", "Start with a small expertly labelled set with clear guidelines; pretrained models and pseudo-labels; active learning to prioritise uncertain examples; implicit labels from operator corrections; synthetic data for rare defects."),
            ],
            [
                q("Which comes first in a design interview?", ["Model architecture", "Clarifying requirements", "Monitoring", "Database choice"], 1, "Everything depends on requirements."),
                q("Which is a guardrail metric?", ["Click-through rate", "p95 latency or cost per request", "NDCG", "mAP"], 1, "Guardrails must not get worse while the main metric improves."),
                q("A feature store's offline store is used to:", ["Serve requests", "Build point-in-time-correct training sets", "Host the model", "Send alerts"], 1, "It holds historical feature values."),
            ],
            [yt("Mock ML system design interviews (video search)", "machine learning system design mock interview")],
        ),
    ],
    "project": {
        "title": "Design exercise: city-scale plate recognition for parking enforcement",
        "brief": "Write a full design doc as you'd present it in a 45-minute interview, using your real plate-detection experience. Timebox the first draft to 90 minutes, then refine.",
        "steps": [
            "Requirements: cameras, fps, latency to decision, precision and recall targets, evidence and privacy rules, budget. Write numbers.",
            "Estimates: images per second, storage per day for crops and evidence, GPUs or edge devices needed.",
            "Architecture diagram: edge detection and cropping, upload, OCR and verification service, rules engine, human review queue, evidence store, dashboards.",
            "Data and labelling plan, including operator corrections as labels and active learning.",
            "Evaluation, rollout (shadow then canary) and monitoring with drift signals and a feedback loop.",
            "Failure modes and fallbacks; then present it out loud in 30 minutes, recorded in the app.",
        ],
    },
}
