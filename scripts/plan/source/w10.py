from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 10: ML system design II, training and serving at scale",
    "summary": "The infrastructure half of ML design: distributed training, orchestrated training pipelines, model serving at scale, vector retrieval, and online experimentation. The weekend exercise designs a real-time vehicle damage assessment API.",
    "lessons": [
        lesson(
            "Distributed training: data, model and pipeline parallelism",
            ["Explain data parallelism and DDP", "Know when model, tensor or pipeline parallelism is needed", "Describe memory-saving techniques for large models"],
            """
When one GPU is too slow or too small:

**Data parallelism (DDP)**: every GPU holds a full model copy and processes a different slice of each batch. After the backward pass, gradients are averaged across GPUs with an **all-reduce**, so all copies stay identical. Scales well until communication dominates. Effective batch = per-GPU batch × GPUs, so you usually scale the learning rate (linear scaling rule plus warmup). Use `torch.nn.parallel.DistributedDataParallel` launched with `torchrun`; use a `DistributedSampler` so each GPU sees different data.

**When the model doesn't fit on one GPU**:
- **Sharded data parallel (FSDP, DeepSpeed ZeRO)**: shard parameters, gradients and optimizer states across GPUs, gathering them only when needed. The default way to train big models today.
- **Tensor parallelism**: split individual matrix multiplications across GPUs (needs very fast links, within a node).
- **Pipeline parallelism**: put different layers on different GPUs and feed micro-batches through like an assembly line to limit idle "bubbles".

**Memory savers on any setup**: mixed precision (bf16), **gradient checkpointing** (recompute activations in backward instead of storing them), gradient accumulation, smaller optimizers (8-bit Adam).

Practical concerns: data loading must keep up (many workers, prefetching, data in fast storage), **checkpoint** regularly so preempted or failed jobs resume, and log per-GPU utilisation to spot bottlenecks.

For your scale (detectors, segmenters), single-node multi-GPU DDP is usually enough; know the rest for interviews.
""",
            ["DDP: full copy per GPU, all-reduce gradients", "FSDP/ZeRO shard params, grads and optimizer state", "Tensor and pipeline parallelism split the model itself", "Checkpointing, bf16 and gradient checkpointing save memory and time"],
            [res("PyTorch: Getting started with DistributedDataParallel", "https://pytorch.org/tutorials/intermediate/ddp_tutorial.html", "docs"), res("Hugging Face: Efficient training on multiple GPUs", "https://huggingface.co/docs/transformers/perf_train_gpu_many", "docs")],
            """
Write (or adapt from the tutorial) a minimal DDP training script for a small CNN on CIFAR-10 using `torchrun --nproc_per_node=2` (on CPU with the gloo backend if you have no GPUs). Use a DistributedSampler, save a checkpoint each epoch only from rank 0, and confirm all ranks finish with identical weights. Write down how the effective batch size and learning rate change with more GPUs.
""",
            [
                q("In DDP, what is synchronised across GPUs each step?", ["The input data", "Gradients, via all-reduce", "The loss function", "Nothing"], 1, "Averaged gradients keep all model copies identical."),
                q("A 30B-parameter model doesn't fit on one GPU even for its optimizer state. Default approach?", ["Plain DDP", "Sharded data parallel (FSDP or ZeRO)", "Smaller batch only", "CPU training"], 1, "Sharding spreads parameters, gradients and optimizer states."),
                q("What does gradient checkpointing trade?", ["Accuracy for speed", "Extra compute for less activation memory", "Memory for accuracy", "Nothing"], 1, "Activations are recomputed in the backward pass instead of stored."),
            ],
            [card("Data vs model parallelism", "Data: same model on each GPU, different data, all-reduce gradients. Model (tensor/pipeline): split the model itself across GPUs."), card("What does FSDP/ZeRO shard?", "Parameters, gradients and optimizer states across data-parallel workers."), card("Linear scaling rule", "When multiplying the global batch by k, multiply the learning rate by about k, with warmup.")],
        ),
        lesson(
            "Training pipelines and orchestration",
            ["Break training into reproducible pipeline steps", "Choose an orchestrator", "Decide when and how to retrain"],
            """
A production training pipeline is a **DAG of steps**, each with versioned inputs and outputs:

1. **Ingest and validate data** (schema, ranges, label sanity, duplicates).
2. **Build the dataset** (point-in-time features or curated image sets, splits, version it).
3. **Train** (config-driven, tracked in MLflow or W&B).
4. **Evaluate** on the golden set and slices; compare to the production model.
5. **Gate**: pass or fail on metrics, latency, fairness.
6. **Register** the model with lineage (data version, code commit, metrics).
7. **Deploy** via the CD process (shadow, canary).

**Orchestrators** run, schedule and retry these steps: **Airflow** (general data pipelines), **Kubeflow Pipelines** and **Vertex AI Pipelines** (Kubernetes-based ML), **Prefect** and **Dagster** (Python-first), **SageMaker Pipelines**, **Metaflow**. Pick based on where your data and infra already live.

**When to retrain**
- **Scheduled** (weekly or monthly): simple, predictable.
- **Triggered**: by drift alerts, a drop in labelled accuracy, or enough new labels.
- **Continual / online learning**: frequent incremental updates for fast-changing domains (ads, news); more complex and risky.

Retraining from scratch vs **fine-tuning from the last model**: fine-tuning is cheaper but can drift or forget; periodic full retrains keep things clean.

Every step should be **idempotent** (re-running gives the same result) and **cached**, so a failure at evaluation doesn't rerun data processing.
""",
            ["Pipeline: validate, build dataset, train, evaluate, gate, register, deploy", "Orchestrators: Airflow, Kubeflow/Vertex, Prefect, Dagster, SageMaker", "Retrain on schedule, on triggers, or continually", "Steps idempotent, cached and versioned"],
            [res("Google Cloud: MLOps continuous delivery and automation pipelines", "https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning", "article"), res("Prefect documentation", "https://docs.prefect.io/", "docs")],
            """
Turn your plate-model training into a small Prefect (or plain Python) pipeline with five tasks: validate data, build dataset version, train (a short run), evaluate against the current model, and register only if the gate passes. Make the eval step fail on purpose and confirm the register step doesn't run. Note which steps you'd cache.
""",
            [
                q("What should happen if a new model fails the evaluation gate?", ["Deploy it anyway", "Stop the pipeline before registration and deployment, and alert", "Retrain forever", "Delete the old model"], 1, "Gates block regressions from reaching production."),
                q("Best retraining trigger for a model whose accuracy depends on seasonal weather?", ["Never retrain", "Drift alerts plus a regular schedule", "Retrain every request", "Only when the code changes"], 1, "Combine predictable schedules with data-driven triggers."),
                q("Why make pipeline steps idempotent?", ["For speed only", "So retries and re-runs don't create inconsistent results", "It's required by Python", "To reduce cost of GPUs"], 1, "Orchestrators retry; steps must be safe to re-run."),
            ],
            [card("Steps of a training pipeline", "Validate data, build versioned dataset, train, evaluate, gate, register with lineage, deploy via CD."), card("Retraining strategies", "Scheduled, triggered (drift, accuracy drop, new labels), continual/online."), card("Name four orchestrators", "Airflow, Kubeflow/Vertex Pipelines, Prefect, Dagster (also SageMaker Pipelines, Metaflow).")],
        ),
        lesson(
            "Model serving at scale",
            ["Design a scalable inference service", "Use batching, autoscaling and model servers", "Reduce cost per prediction"],
            """
At scale, serving is about **throughput per rupee at a latency SLO**.

**Architecture**: load balancer → stateless API layer (auth, validation, pre-processing) → model servers (GPU or CPU pools) → post-processing → response. Keep the API and model tiers separate so each scales independently.

**Model servers**: **NVIDIA Triton** (many frameworks, **dynamic batching**, concurrent model instances, model ensembles), **TorchServe**, **TensorFlow Serving**, **Ray Serve** (Python-native composition), **vLLM** or TGI for LLMs, **KServe** on Kubernetes.

**Throughput levers**
- **Dynamic batching**: wait a few ms to group requests into a batch; set a max queue delay to protect latency.
- Multiple model instances per GPU to overlap pre-processing and compute.
- Optimised engines (TensorRT, ONNX Runtime), FP16/INT8.
- Right hardware: CPUs for small models and low traffic, GPUs for heavy vision at volume.

**Autoscaling** on queue length, GPU utilisation or latency rather than CPU alone; keep warm capacity because GPU nodes and model loading are slow to start. Scale to zero only where cold starts are acceptable.

**Reliability**: timeouts at every hop, retries with backoff for idempotent calls, circuit breakers, rate limiting per client, multi-zone deployment, graceful degradation.

**Cost**: cache repeated requests (same image hash), cascade models (a cheap model handles easy cases, the expensive one only the hard ones), use spot instances for batch jobs, and measure **cost per 1,000 predictions**.
""",
            ["Separate API tier from model tier", "Triton/TorchServe/Ray Serve/KServe; vLLM for LLMs", "Dynamic batching with a max delay", "Autoscale on queue or latency; cascades and caching cut cost"],
            [res("NVIDIA Triton Inference Server documentation", "https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/index.html", "docs"), res("Ray Serve documentation", "https://docs.ray.io/en/latest/serve/index.html", "docs")],
            """
Add simple dynamic batching to your plate-service: requests go into an asyncio queue, a background task collects up to 16 images or waits at most 10 ms, runs one batched ONNX call and resolves each request's future. Compare throughput and p95 latency with and without batching using your async load client at concurrency 32.
""",
            [
                q("What does dynamic batching trade?", ["Accuracy for size", "A few milliseconds of queueing for much higher throughput", "Memory for accuracy", "Nothing"], 1, "Grouping requests raises GPU utilisation at a small latency cost."),
                q("Best autoscaling signal for a GPU inference service?", ["Disk usage", "Queue length, GPU utilisation or latency", "Number of developers", "Time of day only"], 1, "These reflect actual load on the model tier."),
                q("What is a model cascade?", ["Stacking layers", "A cheap model handles easy inputs and escalates hard ones to an expensive model", "Training many models in parallel", "A type of ensemble averaging"], 1, "Cascades cut average cost and latency."),
            ],
            [card("Why separate API and model tiers?", "They have different resource needs and scale independently; API is CPU and stateless, model tier is GPU-heavy."), card("Triton's key features", "Multi-framework, dynamic batching, multiple model instances per GPU, ensembles, metrics."), card("Three ways to cut serving cost", "Caching repeated inputs, model cascades, quantized/optimised engines (plus right-sizing hardware, spot for batch).")],
        ),
        lesson(
            "Retrieval systems and vector search at scale",
            ["Design a two-stage retrieval and ranking system", "Choose and tune an ANN index", "Keep embeddings fresh and consistent"],
            """
Recommendation, search, RAG and duplicate detection share one pattern: **retrieve candidates fast, then rank them carefully**.

**Stage 1: candidate generation / retrieval** from millions to hundreds or thousands of items: embedding similarity (two-tower models: one tower embeds the query or user, one embeds items, trained so matching pairs score high), keyword search (BM25), popularity, rules. Combine several retrievers.

**Stage 2: ranking** of a few hundred candidates with a richer model (gradient-boosted trees or a deep cross model with many features, or a cross-encoder for text), then **re-ranking** for business rules, diversity and freshness.

**ANN indexes**
- **HNSW**: graph-based, high recall and low latency, memory hungry. Tune `M` and `ef_search` for recall vs speed.
- **IVF**: cluster vectors and search only the nearest clusters (`nprobe`); add **PQ** (product quantization) to compress vectors for huge collections.
- Measure **recall@k against exact search** and latency; pick the cheapest index meeting the target.
- Support **metadata filtering** (city, date) efficiently.

**Freshness and consistency**: new items need embeddings quickly (stream them into the index); if you retrain the embedding model, **all** item embeddings must be recomputed with the same version, or queries and items live in different spaces. Version embeddings like models.

For your domain: finding duplicate or similar car-damage photos for fraud checks is exactly this pattern with image embeddings (CLIP or a fine-tuned backbone).
""",
            ["Retrieve candidates fast, then rank richly, then re-rank for rules", "Two-tower models for embedding retrieval", "HNSW (M, ef) vs IVF-PQ (nprobe); measure recall@k vs exact", "Re-embed everything when the embedding model changes"],
            [res("FAISS wiki", "https://github.com/facebookresearch/faiss/wiki", "docs"), res("Google: Recommendation systems course", "https://developers.google.com/machine-learning/recommendation", "course")],
            """
Embed 10,000 images or text items (CIFAR-10 images with a pretrained ResNet, or a text dataset with MiniLM). Build FAISS `IndexFlatIP` (exact), `IndexHNSWFlat` and `IndexIVFFlat`. For 200 queries, measure recall@10 against exact search and query latency for a few settings of `efSearch` and `nprobe`. Plot recall vs latency.
""",
            [
                q("Why use two stages (retrieval then ranking)?", ["It's more accurate to rank everything with a heavy model", "Heavy ranking over millions of items is too slow, so retrieval narrows candidates first", "Ranking is optional", "Retrieval needs labels"], 1, "The cheap stage makes the expensive stage affordable."),
                q("In an IVF index, raising nprobe:", ["Lowers recall and latency", "Raises recall and latency", "Has no effect", "Compresses vectors"], 1, "Searching more clusters finds more true neighbours but takes longer."),
                q("You retrain the item embedding model. What must happen?", ["Nothing", "Recompute all item embeddings with the new model version", "Only new items use the new model", "Delete the index permanently"], 1, "Mixing versions puts vectors in incompatible spaces."),
            ],
            [card("Two-tower model", "Separate encoders for query/user and item, trained so matching pairs have high dot product; item vectors precomputed for ANN retrieval."), card("HNSW vs IVF-PQ", "HNSW: graph, high recall, low latency, more memory. IVF-PQ: clustered and compressed, scales to billions, lower recall per byte."), card("How to evaluate an ANN index", "Recall@k against exact search, latency, memory, and with filters if used.")],
        ),
        lesson(
            "Online experimentation: A/B tests, shadow and canaries",
            ["Design an A/B test for a model change", "Explain sample size, significance and common pitfalls", "Know alternatives like interleaving and bandits"],
            """
Offline gains don't always become online gains, so you test with real users.

**A/B test**: randomly split users (or sessions, or cameras) into control (current model) and treatment (new model). Choose **one primary metric** decided in advance, plus guardrails (latency, errors, complaints).

Key ideas:
- **Randomisation unit**: user-level avoids one user seeing both versions; for city cameras, randomise by camera or zone.
- **Sample size and power**: small effects need lots of traffic. Decide the minimum detectable effect, significance level (often 5%) and power (often 80%) beforehand; compute the needed sample and run for full weekly cycles.
- **Statistical significance**: the p-value is the chance of seeing a difference this big if there were no real effect. Significant isn't the same as important; report the effect size with a confidence interval.

Pitfalls: **peeking** and stopping early when the result looks good (inflates false positives), testing many metrics and picking the winner, novelty effects, network effects between users, and sample ratio mismatch (the split isn't the planned 50/50, a sign of a bug).

Alternatives:
- **Shadow** mode for risk-free comparison on live inputs (no user impact, no outcome metrics).
- **Canary** for safety (small exposure, watch guardrails), not for measuring small gains.
- **Interleaving** for ranking: mix both models' results in one list and see which gets more clicks; needs far less traffic.
- **Multi-armed bandits** shift traffic toward the better variant during the test, trading measurement precision for less regret.
""",
            ["Pick one primary metric and guardrails beforehand", "Plan sample size: effect size, significance, power", "Don't peek; check sample ratio mismatch", "Shadow for safety, canary for rollout, interleaving for ranking"],
            [res("A/B testing (Wikipedia)", "https://en.wikipedia.org/wiki/A/B_testing"), yt("A/B testing for data scientists explained", "ab testing statistics explained data science")],
            """
Simulate an A/B test in Python: control conversion 5.0%, treatment 5.3%. Using `statsmodels` power analysis, compute the sample size per arm for 80% power at 5% significance. Then simulate 1,000 experiments with that size and count how often you detect the effect, and simulate "peeking" daily with early stopping to see how the false-positive rate rises when there is no real effect.
""",
            [
                q("Why decide the primary metric before the test?", ["It's faster", "Choosing it afterwards from many metrics inflates false positives", "Tools require it", "To reduce traffic"], 1, "Post-hoc metric shopping finds noise."),
                q("Your planned 50/50 split shows 53/47 with large traffic. What's this?", ["A great result", "Sample ratio mismatch: likely a bug in assignment or logging", "Normal noise always", "Novelty effect"], 1, "SRM signals the experiment may be invalid."),
                q("Best way to compare two ranking models with little traffic?", ["Long A/B test", "Interleaving", "Shadow mode", "Offline only"], 1, "Interleaving is far more sensitive for rankers."),
            ],
            [card("What is statistical power?", "The probability of detecting a real effect of a given size; commonly planned at 80%."), card("Three A/B pitfalls", "Peeking/early stopping, multiple metrics or post-hoc choices, sample ratio mismatch (also novelty and network effects)."), card("Shadow vs canary vs A/B", "Shadow: compare safely, no user impact. Canary: limit risk during rollout. A/B: measure impact on a metric with statistics.")],
        ),
        mock(
            "Interview practice: training and serving at scale mock",
            "Infrastructure questions. Draw boxes and say the numbers: throughput, latency, GPUs, cost.",
            [
                "How would you train a large detector on 8 GPUs? What changes compared to one GPU?",
                "Design the serving layer for 2,000 image inferences per second with p95 under 150 ms.",
                "How does dynamic batching work and what do you tune?",
                "Design a retrieval system to find similar car-damage photos among 50 million images.",
                "How would you A/B test a new damage-assessment model?",
                "When do you retrain models and how do you automate it safely?",
            ],
            [
                card("Q: 8-GPU training?", "DDP with torchrun and a DistributedSampler; scale LR with global batch and warm up; bf16; make data loading keep up; checkpoint from rank 0; monitor per-GPU utilisation. If the model doesn't fit, FSDP."),
                card("Q: 2,000 img/s, p95 < 150 ms?", "Stateless API tier behind a load balancer; GPU model tier on Triton with TensorRT FP16/INT8 and dynamic batching (max delay ~5 to 10 ms); size GPUs from measured per-GPU throughput plus 30 to 50% headroom across zones; autoscale on queue/latency; timeouts, fallbacks, caching."),
                card("Q: Dynamic batching tuning?", "Collect requests up to a max batch size or max queue delay, run one forward pass. Tune max batch, max delay and instances per GPU against p95 latency and throughput."),
                card("Q: Similar photos among 50M?", "Embed images with a fine-tuned backbone or CLIP; IVF-PQ or HNSW index sharded across nodes; metadata filters; retrieve top-100, re-rank with exact distances or a verifier; stream new images in; version embeddings and re-index on model change; measure recall@k vs exact."),
                card("Q: A/B testing a damage model?", "Randomise by claim or user; primary metric e.g. adjuster override rate or claim cycle time; guardrails latency and complaints; power analysis; run full weeks; no peeking; check SRM; shadow first if risky."),
                card("Q: Retraining automation?", "Orchestrated pipeline: validate data, version dataset, train, evaluate on golden set and slices, gate vs production, register with lineage, canary deploy; triggered by schedule and drift or accuracy alerts; rollback ready."),
            ],
            [
                q("Which component gives dynamic batching and multi-framework model serving?", ["Airflow", "Triton Inference Server", "DVC", "Feast"], 1, "Triton is a model server with built-in dynamic batching."),
                q("Your A/B test is significant after day 1 of a planned 14 days. You should:", ["Stop and ship", "Keep running to the planned duration", "Restart with more metrics", "Switch to shadow"], 1, "Stopping on an early peek inflates false positives and misses weekly cycles."),
                q("FSDP is mainly needed when:", ["Data loading is slow", "The model and optimizer state don't fit on one GPU", "You have one GPU", "Training is too fast"], 1, "Sharding solves memory limits."),
            ],
            [res("Made With ML: MLOps course", "https://madewithml.com/", "course")],
        ),
    ],
    "project": {
        "title": "Design exercise: real-time vehicle damage assessment API",
        "brief": "Design the system behind an insurance app where users photograph their car and get a damage assessment within seconds. Builds on your car-damage segmentation work.",
        "steps": [
            "Requirements: users, photos per claim, peak uploads, latency target, accuracy targets per damage type, human-in-the-loop rules, privacy.",
            "Estimate QPS, storage, and GPU count from a measured per-GPU throughput.",
            "Architecture: upload and quality checks (blur, angle), damage segmentation, part identification, severity model, cost estimator, adjuster review, similar-photo fraud check via vector search.",
            "Serving details: model server, dynamic batching, cascades for easy cases, caching and fallbacks.",
            "Training pipeline: labels from adjuster corrections, active learning, retraining triggers, evaluation gate.",
            "Experiment plan: shadow, then A/B with primary and guardrail metrics. Present it in 30 minutes, recorded.",
        ],
    },
}
