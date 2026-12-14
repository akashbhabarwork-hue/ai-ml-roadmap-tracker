from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 12: ML system design IV, LLM systems and final interview loop",
    "summary": "Finish with the newest design topics and a full rehearsal: LLM and RAG applications, document AI and verification pipelines, responsible AI and privacy, cost and reliability trade-offs, and a complete mock interview loop covering coding, ML, design and behavioural rounds.",
    "lessons": [
        lesson(
            "Designing LLM and RAG applications",
            ["Design a production RAG assistant end to end", "Evaluate LLM systems offline and online", "Control latency, cost and failure modes"],
            """
**Prompt**: "Build an assistant that answers employees' questions from internal documents."

**Clarify**: document volume and formats, update frequency, users and permissions (who can see what), latency (first token < 2 s), accuracy and citation requirements, data residency.

**Architecture**
1. **Ingestion**: parse PDFs, docs, wikis; clean; chunk by structure (headings) with overlap; embed; store vectors + text + metadata + **access control lists** in a vector store; re-index on change.
2. **Query time**: rewrite the query (history-aware), **hybrid retrieval** (BM25 + vectors) filtered by the user's permissions, **re-rank** with a cross-encoder, build a prompt with the top chunks and instructions to cite and to say "I don't know" when the answer isn't there, generate with streaming.
3. **Guardrails**: input checks (prompt injection, PII), output checks (citations exist and support the claims, no leaked restricted content), refusal rules.

**Evaluation**: a curated set of question / answer / source triples. Measure retrieval (recall@k), **faithfulness** (claims supported by retrieved text), answer correctness, and citation accuracy, using human review plus LLM-as-judge checked against humans. Online: thumbs up/down, escalation rate, deflected tickets.

**Latency and cost**: cache embeddings and frequent answers, use a smaller model for routing and query rewriting, cap context size, stream tokens, batch embedding jobs. Track **cost per answered question**.

**Failure modes**: stale index, permission leaks (filter *before* retrieval results reach the LLM), hallucination when retrieval misses, prompt injection inside documents, and long-tail questions. When should you fine-tune instead? When the need is style, format or a narrow skill, not fresh knowledge.
""",
            ["Ingest with structure-aware chunks and access-control metadata", "Hybrid retrieval, re-rank, grounded prompt with citations", "Evaluate retrieval, faithfulness, correctness, citations", "Guardrails for injection, PII and permission leaks"],
            [res("Hugging Face cookbook: Advanced RAG", "https://huggingface.co/learn/cookbook/advanced_rag", "docs"), res("Retrieval-augmented generation (Wikipedia)", "https://en.wikipedia.org/wiki/Retrieval-augmented_generation")],
            """
Extend your Week 4 semantic search into a small RAG app over your own study notes using any LLM API or a local model: hybrid retrieval (add `rank_bm25`), top-5 chunks, a prompt that requires citations and allows "I don't know". Build a 20-question eval set and score retrieval recall@5 and, by hand, faithfulness and correctness. Note your three most common failure types.
""",
            [
                q("Where must document permissions be enforced in an internal RAG assistant?", ["Only in the UI", "At retrieval time, before chunks reach the LLM", "In the LLM's system prompt only", "Nowhere"], 1, "Anything placed in the prompt can leak into the answer."),
                q("Which metric checks whether an answer's claims are supported by the retrieved text?", ["Perplexity", "Faithfulness / groundedness", "BLEU", "Recall@k"], 1, "Faithfulness targets hallucination relative to the context."),
                q("When is fine-tuning a better choice than RAG?", ["For frequently changing facts", "For a consistent style, format or narrow skill", "For citing sources", "Never"], 1, "RAG supplies knowledge; fine-tuning shapes behaviour."),
            ],
            [card("RAG system parts", "Ingestion (parse, chunk, embed, ACL metadata), query rewrite, hybrid retrieval with permission filters, re-rank, grounded generation with citations, guardrails, evaluation."), card("How to evaluate an LLM app", "Curated question/answer/source set; retrieval recall@k, faithfulness, correctness, citation accuracy; human review plus validated LLM-as-judge; online feedback."), card("Top RAG failure modes", "Retrieval misses, stale index, permission leaks, prompt injection in documents, hallucination.")],
        ),
        lesson(
            "Designing a document AI and identity verification pipeline",
            ["Design a multi-model document processing pipeline", "Combine OCR, extraction and verification models", "Design human review and audit for regulated workflows"],
            """
**Prompt**: "Design automated onboarding that verifies a customer's ID document and selfie."

This mixes computer vision, OCR and ML risk scoring under regulation, so it's a great design to have ready.

**Pipeline**
1. **Capture quality checks** on device: blur, glare, cropping, document present (a small detector), with live guidance to the user. Bad captures are the biggest source of failures.
2. **Document classification**: which document type and country; route to the right template.
3. **Detection and OCR**: locate fields, OCR text (and machine-readable zones or QR/barcodes where present), parse and normalise dates and names.
4. **Authenticity checks**: template and font consistency, tampering detection, screen-replay and photocopy detection.
5. **Face match and liveness**: compare selfie embedding with the document photo; **liveness** (passive or active) to stop photos-of-photos and deepfakes.
6. **Cross-checks**: field consistency, checks against authoritative sources where legally allowed, watchlist screening.
7. **Decision**: a risk score combining signals; auto-approve low risk, **human review** for the uncertain band, reject clear fraud, with reasons logged.

**Non-functional requirements dominate**: privacy and data minimisation, encryption, retention limits, consent, regional data rules, an **audit trail** for every decision (model versions, scores, reviewer), fairness across skin tones, ages and document types, and explainable rejection reasons.

**Metrics**: per-stage accuracy (OCR character error rate, face-match false accept and false reject rates at a threshold), end-to-end auto-approval rate, fraud caught, time to decision, review-queue load, drop-off during capture.
""",
            ["Capture quality checks on device prevent most failures", "Classify, detect + OCR, authenticity, face match + liveness, cross-checks, decision", "Human review for the uncertain band, with audit trail", "Privacy, retention, fairness and explainability are core requirements"],
            [res("Optical character recognition (Wikipedia)", "https://en.wikipedia.org/wiki/Optical_character_recognition"), res("NIST: Face recognition technology evaluation (FRTE)", "https://pages.nist.gov/frvt/html/frvt11.html", "article")],
            """
Draw the full pipeline for the prompt above. For each stage, write the model or tool you'd use, its key metric, the threshold trade-off (false accept vs false reject) and what happens on failure. Then list the five fields you'd log for every decision to support an audit, without storing more personal data than needed.
""",
            [
                q("What's usually the biggest cause of failed automatic document verification?", ["GPU outages", "Poor image capture (blur, glare, cropping)", "Database size", "Model file size"], 1, "Guiding users to good captures prevents downstream failures."),
                q("Face-match threshold raised to cut false accepts. What else happens?", ["Nothing", "False rejects rise, so more genuine users go to review", "Latency drops", "Liveness improves"], 1, "Thresholds trade one error type against the other."),
                q("Why keep an audit trail of model versions and scores per decision?", ["To save storage", "Regulated decisions must be explainable and reviewable later", "It speeds up inference", "For training only"], 1, "Auditability is a hard requirement in identity workflows."),
            ],
            [card("Stages of an ID verification pipeline", "Capture quality, document classification, detection + OCR, authenticity checks, face match + liveness, cross-checks, risk decision with human review."), card("Face matching error types", "False accept (impostor accepted) vs false reject (genuine user rejected); set the threshold by risk."), card("Non-functional requirements for regulated ML", "Privacy, data minimisation, retention limits, consent, regional rules, audit trail, fairness, explainability.")],
        ),
        lesson(
            "Responsible AI: fairness, privacy, safety and explainability",
            ["Identify fairness risks and measure them", "Apply privacy techniques in ML systems", "Explain model decisions appropriately"],
            """
Interviewers increasingly expect you to raise these without being asked. A sentence or two in each design is enough, as long as it's concrete.

**Fairness**
- Sources of bias: unrepresentative data (few night images, few plates from some states, few darker skin tones in face data), biased labels, proxies for sensitive attributes, feedback loops.
- Measure **per-group performance** (slices) and fairness metrics where they apply: demographic parity, **equal opportunity** (equal recall across groups), equalised odds. They can conflict; choose with stakeholders based on harm.
- Fixes: collect data for weak groups, reweight, per-group thresholds where legal and appropriate, and monitor slices after launch.

**Privacy**
- Data minimisation: don't collect or keep what you don't need; blur faces and irrelevant plates; set retention periods.
- Access control, encryption at rest and in transit, pseudonymisation.
- Techniques: **federated learning** (train on device, share updates, not data), **differential privacy** (add calibrated noise so individuals can't be inferred), on-device inference.

**Safety and robustness**: adversarial inputs, distribution shift, failure modes with real-world harm; keep humans in the loop for high-stakes decisions and allow appeals.

**Explainability**: global (feature importance, SHAP summaries) and local (SHAP for one prediction, saliency or Grad-CAM for images). Give users **actionable reasons** ("the photo was blurry"), not raw attributions.

**Documentation**: model cards (intended use, metrics by slice, limitations) and datasheets for datasets.
""",
            ["Measure performance per group; fairness metrics can conflict", "Data minimisation, retention, access control; federated learning and differential privacy", "Human in the loop and appeals for high-stakes decisions", "Model cards; actionable explanations"],
            [res("Google: Fairness in ML (Crash Course)", "https://developers.google.com/machine-learning/crash-course/fairness", "course"), res("SHAP documentation", "https://shap.readthedocs.io/en/latest/", "docs")],
            """
Write a one-page model card for your plate detector: intended use, out-of-scope uses, training data summary, metrics overall and by slice (day/night, plate type, distance), known limitations, privacy measures (blurring, retention), and how to report errors. Then run SHAP on your Week 1 tabular model and explain one prediction in plain words.
""",
            [
                q("Equal opportunity as a fairness criterion asks for:", ["Equal accuracy overall", "Equal true positive rates (recall) across groups", "Equal number of predictions", "Equal training data size"], 1, "It focuses on qualified members of each group being treated equally."),
                q("Which technique trains on users' devices without collecting raw data centrally?", ["Differential privacy only", "Federated learning", "Data augmentation", "Distillation"], 1, "Only model updates leave the device."),
                q("What does a model card document?", ["Hardware specs", "Intended use, performance by slice, limitations and ethical considerations", "Source code", "Marketing claims"], 1, "It tells users where the model can be trusted."),
            ],
            [card("Three sources of ML bias", "Unrepresentative data, biased labels, proxies and feedback loops."), card("Federated learning vs differential privacy", "Federated: data stays on device, updates are aggregated. Differential privacy: calibrated noise bounds what can be learned about any individual."), card("Contents of a model card", "Intended and out-of-scope uses, data, metrics overall and by slice, limitations, ethical considerations.")],
        ),
        lesson(
            "Trade-offs, cost and reliability: putting a design together",
            ["Make and defend trade-offs explicitly", "Estimate and reduce cost", "Design for failures and graceful degradation"],
            """
Strong candidates don't just list components; they **justify choices with trade-offs** and numbers. Recurring trade-offs to have ready:

- **Accuracy vs latency vs cost**: bigger model, cascade, or distilled model?
- **Freshness vs complexity**: streaming features and continual training vs daily batch.
- **Precision vs recall**: set by the cost of each error, often with a human-review band in between.
- **Build vs buy**: managed services (cloud OCR, vector DB, model hosting) vs self-hosted; consider cost at scale, data residency, lock-in, team skills.
- **Edge vs cloud**: privacy and latency vs control and model size.
- **Simplicity vs performance**: start simple, add complexity when metrics justify it.

**Cost model**: list the big drivers (GPU-hours for serving and training, storage, data transfer, labelling) and estimate monthly cost; then reduce it with quantization, batching, cascades, caching, spot instances for training, and storing less.

**Reliability**: define **SLOs** (e.g. 99.9% of requests under 300 ms); design redundancy across zones, timeouts, retries, circuit breakers, queue-based buffering for spikes, idempotent processing, **fallbacks** (previous model, rules, human), and clear runbooks and alerts.

**Wrap-up script** for the last minutes of any design interview: "The main risks are X and Y; I'd monitor them with A and B. With more time I'd improve C. If scale grew 10×, the first bottleneck would be D, and I'd address it with E."
""",
            ["Name the trade-off with every major choice", "Estimate monthly cost from GPU-hours, storage, transfer, labelling", "SLOs, redundancy, timeouts, fallbacks, runbooks", "Close with risks, monitoring, next steps and 10× bottleneck"],
            [res("Google SRE book (free online)", "https://sre.google/sre-book/table-of-contents/", "book"), res("AWS Well-Architected: Machine Learning Lens", "https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html", "docs")],
            """
Take your Week 9 parking-enforcement design. Add a cost estimate per month (GPU or edge hardware, storage, bandwidth, labelling hours) with assumptions, three explicit trade-off decisions with the option you rejected, SLOs, and a failure table (component, failure, detection, fallback). Practise the wrap-up script out loud for it.
""",
            [
                q("Which is the best way to present a design choice?", ["State it as the only option", "State the choice, the main alternative and why you chose it given the requirements", "Avoid choosing", "List every tool you know"], 1, "Interviewers score reasoning about trade-offs."),
                q("What is an SLO?", ["A model type", "A target for service reliability, such as 99.9% of requests under 300 ms", "A labelling guideline", "A database"], 1, "SLOs define what 'reliable enough' means."),
                q("At 10× traffic, what should your wrap-up mention?", ["Nothing changes", "The first bottleneck and how you'd address it", "Rewriting everything", "Removing monitoring"], 1, "It shows you understand scaling limits."),
            ],
            [card("Recurring ML design trade-offs", "Accuracy/latency/cost, freshness/complexity, precision/recall, build/buy, edge/cloud, simplicity/performance."), card("Main ML cost drivers", "Serving and training compute (GPU-hours), storage, data transfer, labelling."), card("Design interview wrap-up script", "Main risks and how to monitor them; what you'd improve next; first bottleneck at 10× and the fix.")],
        ),
        lesson(
            "Final review: weak spots, cheat sheet and interview logistics",
            ["Review every weak area from the past 11 weeks", "Build a one-page cheat sheet", "Prepare logistics and questions for interviewers"],
            """
Today is consolidation, not new material.

**1. Revisit the topics that were shaky at the start** and check you can now say each in 30 seconds:
- Bias vs variance (high bias = underfit, both errors high; high variance = overfit, big gap).
- Precision vs recall (precision: of what I flagged; recall: of what exists).
- Backprop uses training batches only; validation is forward-only.
- Self-attention: softmax(QKᵀ/√d_k)V, with why each part exists.

**2. Flashcards**: clear today's review queue in the app and note any card you've failed more than twice; rewrite it in your own words.

**3. One-page cheat sheet** (handwritten is fine): formulas (precision, recall, F1, IoU, Dice, attention, quantization), the design framework, the 2-minute project stories' key numbers, and your DSA patterns list (hash map, two pointers, sliding window, stack, binary search, BFS/DFS, heap, backtracking, DP, intervals).

**4. Logistics**: for each company (Infosys, Accenture and others), note the round format if known (online test, technical, managerial, HR), the role's tech stack from the job description, and map your projects to it. Prepare your introduction (60 seconds), your reasons for the move, notice period and salary expectations.

**5. Questions to ask them**: how models get to production, how they monitor them, team size and mentoring, what success looks like in six months.

**6. DSA**: today's problems finish the 143-problem path. Tomorrow and Sunday, re-solve ten you found hardest without looking.
""",
            ["Say each former weak spot in 30 seconds", "One-page cheat sheet: formulas, framework, project numbers, DSA patterns", "Know each company's round format and stack", "Prepare a 60-second intro and questions for them"],
            [res("Huyen Chip: ML interviews book", "https://huyenchip.com/ml-interviews-book/", "book"), res("NeetCode roadmap (pattern review)", "https://neetcode.io/roadmap", "practice")],
            """
Record a 60-second self-introduction and play it back. Write the cheat sheet. Then pick the ten hardest DSA problems from your history and list them for re-solving this weekend, with the pattern each one uses.
""",
            [
                q("Which statement is correct?", ["High variance = train and val error both high", "High bias = train and val error both high", "More data fixes high bias", "Regularization increases variance"], 1, "Underfitting shows high error on both sets."),
                q("Recall is:", ["TP / (TP + FP)", "TP / (TP + FN)", "TN / (TN + FP)", "(TP + TN) / total"], 1, "Of all real positives, the fraction found."),
                q("Attention output is:", ["softmax(QKᵀ)V without scaling", "softmax(QKᵀ/√d_k)V", "QKV", "softmax(V)QK"], 1, "Scaled dot-product attention."),
            ],
            [card("30-second answer: bias vs variance", "Bias: model too simple, both errors high (underfit). Variance: fits noise, train low and val high (overfit). Compare the two errors and the gap."), card("30-second answer: precision vs recall", "Precision = TP/(TP+FP), how many flags were right. Recall = TP/(TP+FN), how many real ones were found. Choose by the cost of false alarms vs misses."), card("DSA pattern list", "Hash map, two pointers, sliding window, stack, binary search, linked list, trees (DFS/BFS), trie, heap, backtracking, graphs (BFS/DFS/topo/Dijkstra), DP, greedy, intervals, bit tricks.")],
        ),
        mock(
            "Final mock interview loop",
            "A full rehearsal of a real interview day. Do it in one sitting if you can (about 2.5 hours with short breaks), or split across the weekend. Ask a friend or colleague to play interviewer for at least one round.",
            [
                "Round 1, coding (40 min): solve two DSA problems you haven't seen (one medium, one medium-hard) in Python, talking through your approach and complexity.",
                "Round 2, ML fundamentals (30 min): bias/variance, metrics for an imbalanced problem, regularization, backprop, and transformers/self-attention.",
                "Round 3, Python and engineering (20 min): GIL and concurrency, testing ML code, packaging, profiling.",
                "Round 4, ML system design (45 min): design a real-time vehicle damage assessment or traffic analytics system, using the full framework.",
                "Round 5, project deep-dive and behavioural (25 min): your plate detection on Android in two minutes, then follow-ups, plus two STAR stories.",
                "Afterwards: score each round 0 to 2 per area, list the three weakest answers, and schedule a 20-minute fix for each next week.",
            ],
            [
                card("Q: Opening of a design round?", "Restate the problem, ask clarifying questions, write requirements as numbers, then state the plan: metrics, data, model, serving, monitoring, wrap-up."),
                card("Q: Coding round habits?", "Clarify inputs and edge cases, state brute force, then optimise and give complexity before coding, test with a small example, handle edge cases aloud."),
                card("Q: 60-second introduction outline?", "Current role and domain (AI/ML engineer, computer vision on edge), two strongest projects with one number each, what you're looking for and why this company."),
                card("Q: How do you end any interview well?", "Ask one or two thoughtful questions about how they ship and monitor models and what success looks like, and thank them."),
            ],
            [
                q("In a coding round, what should come before writing code?", ["Nothing", "Clarifying the problem, an approach and its complexity", "Optimising variable names", "Writing tests only"], 1, "Interviewers assess problem-solving as much as code."),
                q("Best way to start an ML design round?", ["Pick YOLO", "Clarify requirements and constraints with numbers", "Draw Kubernetes", "Talk about your degree"], 1, "Everything depends on requirements."),
                q("After the mock loop, what should you do?", ["Nothing", "Score each round, find the three weakest answers and schedule fixes", "Start a new topic", "Delete the recordings"], 1, "Targeted review closes gaps fastest."),
            ],
            [res("Huyen Chip: ML interviews book", "https://huyenchip.com/ml-interviews-book/", "book")],
        ),
    ],
    "project": {
        "title": "Design exercise: timed whiteboard design plus portfolio polish",
        "brief": "Do one fully timed design under interview conditions on a fresh prompt, then make your portfolio ready to send to recruiters.",
        "steps": [
            "Timed design (45 min, recorded): 'Design a system to detect and read license plates from dashcam videos uploaded by a ride-hailing fleet.' Use the full framework and the wrap-up script.",
            "Review the recording: did you write numbers, name trade-offs and cover monitoring? Note two improvements.",
            "Portfolio: make sure each project repo (Weeks 1 to 8) has a README with problem, approach, results table and how to run it.",
            "Add your three design docs (Weeks 9 to 11) to a 'system-design' repo or folder with diagrams.",
            "Update your resume bullets with numbers from these projects (latency, size, mAP, throughput).",
            "Share the portfolio link with a friend for feedback before you apply.",
        ],
    },
}
