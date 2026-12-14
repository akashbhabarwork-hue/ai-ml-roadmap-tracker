from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 8: MLOps II, edge deployment, quantization and monitoring",
    "summary": "Make the plate model Android-ready and interview-sharp on your strongest topic: on-device runtimes, FP16 and INT8 quantization with calibration, pruning and distillation, monitoring and drift, and telling your project stories well.",
    "lessons": [
        lesson(
            "On-device deployment: LiteRT (TFLite), ONNX Runtime Mobile and delegates",
            ["Compare mobile runtimes and their export paths", "Explain hardware delegates (GPU, NNAPI, NPU)", "Keep pre-processing identical between Python and Android"],
            """
**Runtimes on Android**
- **LiteRT** (the new name for TensorFlow Lite): `.tflite` files, small runtime, **delegates** for GPU and NPUs. Ultralytics exports with `format=tflite` (FP32, FP16, or INT8 with `int8=True` and calibration data).
- **ONNX Runtime Mobile**: run `.onnx`/`.ort` models, with execution providers such as NNAPI or XNNPACK.
- **ExecuTorch**: PyTorch's on-device runtime, newer, with backends for mobile chips.
- Vendor SDKs (Qualcomm, MediaTek) squeeze out more on specific chips.

**Delegates / execution providers** move supported ops to the GPU, DSP or NPU. Unsupported ops fall back to CPU, and every switch between devices costs time, so a model that is 95% delegated can still be slow. Check the delegate's op coverage and profile with the LiteRT benchmark tool. NNAPI is deprecated in recent Android versions, so GPU delegate and vendor paths matter more.

**Edge constraints**: app size (model MBs), RAM, latency per frame, battery and heat (sustained FPS drops when the phone throttles), and wildly different hardware across devices. Test on a low-end phone, not only your own.

**Pre-processing parity** is the most common silent bug: RGB vs BGR, letterbox vs stretch resize, normalisation (0 to 1 vs mean/std), and image orientation from EXIF or the camera sensor. Write a test that runs the same image through the Python and Android pipelines and compares input tensors.

Choosing input resolution is a big lever: 640 → 320 is roughly 4× fewer pixels, but small or distant plates suffer. Measure recall on small plates before choosing.
""",
            ["LiteRT (TFLite), ONNX Runtime Mobile, ExecuTorch", "Delegates speed up supported ops; CPU fallbacks cost time", "Test on low-end devices; watch thermal throttling", "Pre-processing parity (RGB/BGR, resize, normalisation, orientation)"],
            [res("Google AI Edge: LiteRT overview", "https://ai.google.dev/edge/litert", "docs"), res("Ultralytics: TFLite export", "https://docs.ultralytics.com/integrations/tflite/", "docs")],
            """
Export your plate model to TFLite FP32 and FP16 with Ultralytics. Run both with the Python `tflite_runtime` or `ai_edge_litert` interpreter on 20 val images and compare outputs and mAP with the ONNX model. If you can, use the LiteRT benchmark tool or your Android app to measure latency with CPU and GPU delegates. Write down which ops (if any) fall back to CPU.
""",
            [
                q("A model is 90% delegated to GPU but slower than pure CPU. Likely reason?", ["GPU is always slower", "Data moves back and forth between GPU and CPU for unsupported ops", "The model is too small to load", "FP32 isn't allowed"], 1, "Partitioning overhead can outweigh the GPU speed-up."),
                q("Your Android app's detections are worse than in Python on the same photos. First check?", ["Retrain", "Pre-processing parity: color order, resize method, normalisation, rotation", "Upgrade the phone", "Increase confidence threshold"], 1, "Mismatched inputs silently degrade accuracy."),
                q("What is LiteRT?", ["A new detector", "The new name for TensorFlow Lite, Google's on-device runtime", "A quantization method", "An ONNX tool"], 1, "Google renamed TFLite to LiteRT in 2024."),
            ],
            [card("Three Android inference runtimes", "LiteRT (TFLite), ONNX Runtime Mobile, ExecuTorch (plus vendor SDKs)."), card("What is a delegate?", "A backend that runs supported ops on GPU/DSP/NPU; unsupported ops fall back to CPU."), card("Top edge constraints", "Latency, model size, RAM, battery and thermal throttling, device diversity.")],
        ),
        lesson(
            "Quantization deep dive: FP16, INT8, calibration and QAT",
            ["Explain how INT8 quantization maps floats to integers", "Choose between dynamic, static post-training quantization and QAT", "Measure and recover accuracy loss"],
            """
You already know the names; this lesson makes the answer precise.

**Affine quantization**: real value r ≈ scale × (q − zero_point), with q an 8-bit integer. **Scale** and **zero point** come from the range of values seen. **Symmetric** quantization (zero point 0) is common for weights; **asymmetric** for activations like ReLU outputs that are all positive.

**Granularity**: **per-tensor** (one scale for the whole tensor) vs **per-channel** (one scale per output channel). Per-channel weights preserve accuracy much better for convolutions and are standard.

**Types**
- **FP16**: halves size, near-zero accuracy loss, fast on mobile GPUs. Safe first step.
- **Dynamic quantization**: weights INT8, activations quantized on the fly. Good for linear/LSTM-heavy CPU models.
- **Static post-training quantization (PTQ)**: weights and activations INT8; needs a **calibration set** (a few hundred representative images: day, night, rain, different plates and cameras) to estimate activation ranges with min-max, percentile or entropy (KL) methods. Calibration data that doesn't represent production causes clipping or wasted range.
- **Quantization-aware training (QAT)**: insert fake-quant ops during fine-tuning so the model learns to tolerate rounding. Use when PTQ loses too much.

**What to measure**: size, latency on the target device, and accuracy **per slice** (small plates, night), because quantization often hurts the hard cases first. Detection heads and the first and last layers are sensitive; keeping them in higher precision (**mixed precision**) often recovers most of the loss.

Expect roughly 4× smaller than FP32 and 1.5 to 3× faster on CPUs/NPUs with INT8 kernels.
""",
            ["r ≈ scale × (q − zero_point)", "Per-channel weight scales beat per-tensor", "Static PTQ needs a representative calibration set", "QAT when PTQ loses too much; check accuracy per slice"],
            [res("Google AI Edge: Post-training quantization", "https://ai.google.dev/edge/litert/models/post_training_quantization", "docs"), res("ONNX Runtime: Quantize ONNX models", "https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html", "docs")],
            """
Build a calibration set of 200 to 300 images stratified across conditions. Produce an INT8 version of your plate model (Ultralytics `int8=True` for TFLite with `data=` pointing at the calibration set, or ONNX Runtime static quantization). Compare FP32, FP16 and INT8 on size, CPU latency and mAP50-95 overall and for small plates and night images. Then try calibrating with only daytime images and see what happens to night accuracy.
""",
            [
                q("Why does static INT8 quantization need calibration data?", ["To train the weights", "To estimate activation ranges so scales and zero points fit real inputs", "To compute gradients", "To pick the opset"], 1, "Activations vary with input, so their ranges must be measured on representative data."),
                q("Per-channel vs per-tensor weight quantization:", ["Per-tensor is more accurate", "Per-channel keeps more accuracy because each channel gets its own scale", "They're identical", "Per-channel only works on GPUs"], 1, "Channels have very different ranges; one shared scale wastes precision."),
                q("INT8 PTQ drops night-time recall by 8 points. Sensible next steps?", ["Ship it anyway", "Add night images to the calibration set, keep sensitive layers in higher precision, or try QAT", "Switch to FP64", "Remove the night images from evaluation"], 1, "Representative calibration, mixed precision and QAT are the standard fixes."),
            ],
            [card("Affine quantization formula", "real ≈ scale × (int − zero_point)"), card("Dynamic vs static PTQ vs QAT", "Dynamic: weights INT8, activations quantized at runtime. Static: both INT8 using calibration ranges. QAT: simulate quantization during training to learn robustness."), card("Calibration methods for activation ranges", "Min-max, percentile clipping, entropy/KL divergence.")],
        ),
        lesson(
            "Making models smaller and faster: pruning, distillation and compilers",
            ["Explain structured vs unstructured pruning", "Describe knowledge distillation", "Know what TensorRT and graph compilers do"],
            """
Quantization is one tool. The others:

**Pruning** removes weights.
- **Unstructured** pruning zeroes individual small weights. High sparsity is possible, but dense hardware doesn't speed up unless it has sparse kernels, so you mostly save disk size after compression.
- **Structured** pruning removes whole channels, filters, heads or layers. The model really becomes smaller and faster on normal hardware, but accuracy drops more, so fine-tune afterwards.

**Knowledge distillation**: train a small **student** to match a large **teacher**'s soft outputs (logits softened by a temperature) as well as the true labels. Soft targets carry "dark knowledge" about which wrong classes are close. For detection, students can also mimic the teacher's features. A common path: distil YOLO-m into YOLO-n for the phone.

**Architecture choices** often beat compression: a smaller model variant, lower input resolution, depthwise-separable convolutions (MobileNet-style), or efficient detectors designed for edge.

**Compilers and runtimes**:
- **TensorRT** (NVIDIA GPUs, Jetson): fuses layers, picks the fastest kernels for the exact GPU, supports FP16/INT8. Big speed-ups for server or Jetson deployments.
- **OpenVINO** for Intel CPUs, **torch.compile** for PyTorch graphs, **TVM** for many targets.
- **Operator fusion** (conv + batchnorm + activation into one op) is part of most of them.

Interview framing: always say the trade-off triangle **accuracy vs latency vs size**, and that you choose with measurements on the target device.
""",
            ["Unstructured pruning: sparse weights, little real speed-up", "Structured pruning: remove channels, real speed-up, fine-tune after", "Distillation: student mimics teacher's soft outputs", "TensorRT/OpenVINO fuse ops and pick fast kernels"],
            [res("Distilling the Knowledge in a Neural Network (arXiv)", "https://arxiv.org/abs/1503.02531", "article"), res("PyTorch: Pruning tutorial", "https://pytorch.org/tutorials/intermediate/pruning_tutorial.html", "docs")],
            """
On a small classifier (for example a ResNet-18 fine-tuned on a few car classes, or CIFAR-10), apply 50% unstructured L1 pruning with `torch.nn.utils.prune` and measure accuracy and latency; then try structured channel pruning and compare. If time allows, distil a ResNet-18 teacher into a tiny CNN student with a temperature-softened KL loss plus cross-entropy, and compare against the same student trained on labels only.
""",
            [
                q("Why does 70% unstructured sparsity often give no speed-up?", ["The model gets bigger", "Dense hardware still multiplies the zeros unless sparse kernels are used", "Pruning adds layers", "It changes the input size"], 1, "Speed-ups need structured sparsity or hardware support."),
                q("In distillation, why soften the teacher's outputs with a temperature?", ["To speed up training", "To expose the relative probabilities of wrong classes (dark knowledge)", "To quantize the student", "To remove labels"], 1, "Soft targets carry more information than one-hot labels."),
                q("Which tool targets NVIDIA GPUs and Jetson with fused, tuned kernels?", ["OpenVINO", "TensorRT", "LiteRT", "DVC"], 1, "TensorRT builds an engine optimised for a specific NVIDIA GPU."),
            ],
            [card("Structured vs unstructured pruning", "Unstructured: zero individual weights (sparse, little speed-up). Structured: remove channels/heads/layers (real speed-up, more accuracy loss)."), card("Knowledge distillation loss", "α · KL(softmax(teacher/T) || softmax(student/T)) · T² + (1−α) · cross-entropy with true labels."), card("Trade-off triangle for edge models", "Accuracy vs latency vs size, decided by measurements on the target device.")],
        ),
        lesson(
            "Monitoring, drift and the feedback loop",
            ["Separate system, data and model monitoring", "Detect data drift and concept drift", "Design a feedback loop that turns production errors into training data"],
            """
A model that was good at launch degrades as the world changes: new plate designs, a new camera, monsoon weather.

**Three layers of monitoring**
1. **System**: latency, throughput, errors, CPU/GPU/memory (Prometheus + Grafana, cloud monitoring).
2. **Data**: input statistics vs training: image brightness, resolution, blur, camera id, class mix of predictions, confidence distribution.
3. **Model quality**: true accuracy needs labels, which arrive late or never. Use **proxies** (confidence drops, rate of "no plate found", OCR failure rate, user corrections) plus regular human labelling of a sample.

**Drift**
- **Data (covariate) drift**: input distribution P(x) changes (new camera, night-heavy traffic).
- **Concept drift**: the relationship P(y|x) changes (a new plate format the model has never seen called "plate").
- **Label/prior shift**: class proportions change.

Detect with statistical tests per feature: **PSI** (population stability index; above ~0.2 is often treated as significant), **KS test** for continuous features, chi-squared for categorical, or distances between embedding distributions for images. Alert on sustained changes, not single spikes.

**Feedback loop**: log inputs (with privacy rules: blur faces, retention limits) and predictions; route low-confidence and disagreeing cases to **human review**; add the corrected labels to a versioned dataset; retrain on a schedule or trigger; pass the eval gate; canary. This is the offline-learning pipeline you've been planning at work.
""",
            ["Monitor system, data and model quality separately", "Data drift = P(x) changes; concept drift = P(y|x) changes", "PSI, KS and chi-squared tests; embedding distances for images", "Feedback loop: log, review low-confidence cases, relabel, retrain, gate, canary"],
            [res("Evidently AI documentation", "https://docs.evidentlyai.com/", "docs"), res("Concept drift (Wikipedia)", "https://en.wikipedia.org/wiki/Concept_drift")],
            """
Simulate drift: take your validation images and make a "drifted" set by darkening and blurring half of them. Compute per-image features (mean brightness, Laplacian variance for blur, model confidence) for both sets, then PSI and a KS test per feature. Show which features flag drift and how much mAP drops. Sketch, in five bullet points, the feedback loop you'd build for the plate model.
""",
            [
                q("A new plate design appears that the model misreads, while image quality is unchanged. This is:", ["Data drift only", "Concept drift", "No drift", "Label noise in training"], 1, "The mapping from input to correct output changed for that kind of plate."),
                q("You have no ground-truth labels in production. Which signal is a reasonable proxy?", ["Training loss", "Shift in confidence distribution and rate of downstream failures (e.g. OCR rejects)", "Model file size", "Number of layers"], 1, "Proxies stand in until labels arrive."),
                q("A PSI of 0.35 on mean brightness suggests:", ["No change", "A significant shift in that feature's distribution", "The model is broken", "Perfect stability"], 1, "PSI above about 0.2 is commonly read as a significant shift."),
            ],
            [card("Data drift vs concept drift", "Data drift: P(x) changes. Concept drift: P(y|x) changes."), card("Three layers of ML monitoring", "System health, input data distribution, model quality (labels or proxies)."), card("Steps of a production feedback loop", "Log inputs and predictions, sample and route uncertain cases to human review, add labels to versioned data, retrain, eval gate, canary.")],
        ),
        lesson(
            "Project storytelling and behavioural answers",
            ["Tell each of your projects in two minutes with numbers", "Answer behavioural questions with STAR", "Prepare honest answers about failures and trade-offs"],
            """
Technical rounds at Infosys, Accenture and similar companies almost always include "tell me about a project" and a few behavioural questions. They're scored on clarity, your own contribution, numbers and judgement.

**Two-minute project story** (prepare for plate detection on Android, car-damage segmentation, 3D floor plans, 360 spin pipeline):
1. **Problem and why it mattered** (one sentence, with the user or business impact).
2. **Constraints**: data size, latency target, device, accuracy target.
3. **What you did**: your decisions, not the team's, and the alternatives you rejected and why.
4. **Results with numbers**: mAP before and after, model size (MB), latency (ms on which device), cost.
5. **What you'd do next** or what you learned.

**STAR** for behavioural questions: **Situation**, **Task**, **Action** (most of the time goes here, say "I"), **Result** (numbers, and what you learned).

Prepare stories for: a technical disagreement, a deadline you nearly missed, a model that failed in production, learning something new fast, explaining a technical result to a non-technical manager, and handling unclear requirements.

Honesty wins: "I don't know, but here's how I'd find out" beats bluffing, and a well-told failure with a lesson is often the strongest story. Also prepare two or three questions to ask the interviewer about the team's ML stack and how models get to production.
""",
            ["Project story: problem, constraints, decisions, numbers, next steps", "STAR, with most time on your Actions", "Prepare six behavioural stories in advance", "Honesty about gaps beats bluffing"],
            [res("STAR method (Wikipedia)", "https://en.wikipedia.org/wiki/Situation,_task,_action,_result"), yt("Mock behavioural interview for software engineers", "behavioral interview star method software engineer mock")],
            """
Write two-minute stories for your four main projects following the five-part structure, with real numbers. Record each in the app and play it back; cut anything that isn't your decision or a result. Then write STAR outlines for the six behavioural prompts listed in this lesson.
""",
            [
                q("In STAR, where should most of your answer go?", ["Situation", "Task", "Action", "Result"], 2, "Interviewers assess what you did and how you decided."),
                q("Which project answer is strongest?", ["'We built a detector and it worked well'", "'I cut the model from 12 MB to 3 MB with INT8 PTQ at a 0.8-point mAP cost, so it ran at 25 FPS on a mid-range phone'", "'The team used YOLO'", "'It was a hard project'"], 1, "Specific decisions and numbers show ownership and judgement."),
                q("Asked about something you don't know, the best response is:", ["Guess confidently", "Say you don't know and explain how you'd reason about or find it", "Change the subject", "Stay silent"], 1, "It shows honesty and problem-solving."),
            ],
            [card("Five parts of a two-minute project story", "Problem and impact; constraints; your decisions and rejected alternatives; results with numbers; next steps or lessons."), card("STAR", "Situation, Task, Action (most time, use 'I'), Result (numbers and lessons)."), card("Six behavioural stories to prepare", "Disagreement, tight deadline, production failure, fast learning, explaining to non-technical people, unclear requirements.")],
        ),
        mock(
            "Interview practice: deployment and project deep-dive mock",
            "Your strongest area plus project storytelling. Aim to sound like the person who owns the plate model end to end.",
            [
                "Tell me about your license plate detection project in two minutes.",
                "How did you get the model running on Android? What were the trade-offs?",
                "Explain INT8 quantization and calibration. What can go wrong?",
                "How would you monitor this model in production and know when to retrain?",
                "Pruning vs quantization vs distillation: when would you use each?",
                "Tell me about a time a model didn't work as expected. What did you do?",
            ],
            [
                card("Q: Android deployment trade-offs?", "Chose a small YOLO variant and input size by measuring recall on small plates vs latency; exported to TFLite with FP16 then INT8; checked delegate op coverage; ensured preprocessing parity; tested on low-end devices for latency, RAM and thermal throttling."),
                card("Q: INT8 and calibration?", "Map floats to 8-bit ints with scale and zero point (per-channel for weights). Static PTQ estimates activation ranges on a representative calibration set. Risks: unrepresentative calibration (e.g. no night images), sensitive layers, outliers; fix with better calibration data, mixed precision or QAT; check per-slice accuracy."),
                card("Q: Monitoring and retraining?", "System metrics (latency, errors), input stats (brightness, blur, camera), confidence and OCR-failure proxies, periodic human-labelled samples; PSI/KS drift alerts; retrain when quality proxies or labelled accuracy drop, via a gated, canaried pipeline."),
                card("Q: Pruning vs quantization vs distillation?", "Quantization first: big size/latency wins, little accuracy loss. Structured pruning when compute must drop further. Distillation when you need a smaller architecture to keep a big model's accuracy. Often combined."),
                card("Q: Model didn't work as expected?", "Use STAR: e.g. INT8 model lost night recall; I did error analysis by slice, found calibration set was daytime-only, rebuilt it stratified by conditions, recovered most of the loss, and added per-slice checks to the eval gate."),
            ],
            [
                q("Best first optimisation for an edge detector that's slightly too slow?", ["Retrain from scratch", "FP16 or INT8 quantization and a smaller input size, measured on device", "Add more layers", "Switch to FP64"], 1, "Cheap, reversible wins with measurement."),
                q("Which signal can show concept drift before labels arrive?", ["Training loss", "Rising OCR rejection rate on detected plates", "Docker image size", "Number of commits"], 1, "Downstream failures are a useful proxy."),
                q("Your project story should mainly highlight:", ["What the team did", "Your decisions, trade-offs and measured results", "The tools' marketing names", "How hard it was"], 1, "Ownership and judgement are what's being assessed."),
            ],
            [res("Google: Rules of Machine Learning", "https://developers.google.com/machine-learning/guides/rules-of-ml", "article")],
        ),
    ],
    "project": {
        "title": "Android-ready plate model: FP16 vs INT8 report",
        "brief": "Produce the deployment decision for your plate model with evidence: export variants, calibrate INT8 properly, benchmark on device, check accuracy per slice, and add drift logging hooks. This is the strongest project in your portfolio.",
        "steps": [
            "Export FP32, FP16 and INT8 TFLite (and optionally ONNX INT8) from the same checkpoint.",
            "Build a stratified calibration set (day, night, rain, plate types, cameras) and document how you chose it.",
            "Benchmark size, latency (CPU and GPU delegate) and peak RAM on at least one mid-range and one low-end phone, or with the benchmark tool.",
            "Report mAP50-95 overall and per slice; if INT8 loses too much, try mixed precision or more representative calibration.",
            "Add lightweight logging of input brightness, blur and confidence so drift can be computed later.",
            "Write the decision in a one-page README with a table and recommendation, and record a 2-minute explanation.",
        ],
    },
}
