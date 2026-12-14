from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 4: Transformers II, in practice",
    "summary": "Train transformers properly, fine-tune pretrained models, connect transformers to your vision work (ViT, DETR), make inference fast with a KV cache, and use embeddings for retrieval. The weekend project fine-tunes a model against a strong baseline.",
    "lessons": [
        lesson(
            "Training transformers well: optimizers, schedules, debugging",
            ["Set up AdamW with warmup and cosine decay", "Use gradient clipping and mixed precision", "Debug a model that won't learn"],
            """
Transformers are sensitive to optimisation settings. The standard recipe:
- **AdamW** with weight decay around 0.01 to 0.1 (not on biases and LayerNorm weights), betas (0.9, 0.95 or 0.999).
- **Learning-rate warmup**: ramp up linearly over the first few hundred to few thousand steps, because early Adam statistics are noisy and large early steps can wreck training. Then **cosine decay** toward ~10% of the peak.
- **Gradient clipping** at a global norm of 1.0 to survive spikes.
- **Mixed precision** (`torch.autocast` with bf16, or fp16 with a GradScaler) for roughly 2× speed and half the activation memory.
- **Gradient accumulation** to reach a larger effective batch when memory is short.

**Debugging checklist when loss won't drop**
1. **Overfit one batch**: a correct model can drive loss near zero on 1 batch. If it can't, there's a bug, not a tuning problem.
2. Check the initial loss: for V classes it should be about ln(V) (for 65 characters, about 4.17). Much higher means bad initialisation or logits scale.
3. Check shapes and that targets are shifted correctly; check the causal mask.
4. Check `model.train()` vs `model.eval()` and `zero_grad`.
5. Learning-rate range test: sweep lr upward and find where loss falls fastest.
6. Watch gradient norms; NaNs often trace back to fp16 overflow or lr.
""",
            ["AdamW + warmup + cosine decay is the default", "Clip gradients at norm 1.0", "Overfit one batch before tuning anything", "Initial loss should be about ln(vocab size)"],
            [res("PyTorch: Automatic mixed precision", "https://pytorch.org/docs/stable/amp.html", "docs"), res("Andrej Karpathy: A recipe for training neural networks", "https://karpathy.github.io/2019/04/25/recipe/")],
            """
Take your tiny GPT from Saturday. Add linear warmup (200 steps) plus cosine decay with `torch.optim.lr_scheduler.LambdaLR`, gradient clipping, and bf16 or fp16 autocast if you have a GPU. First prove you can overfit a single batch to near-zero loss. Then compare val loss with and without warmup at a learning rate of 1e-3.
""",
            [
                q("Initial loss of a fresh char model with 65 characters should be about:", ["0", "ln(65) ≈ 4.17", "65", "1"], 1, "Uniform predictions over 65 classes give cross-entropy ln(65)."),
                q("Why use learning-rate warmup?", ["To save memory", "Early optimizer statistics are unreliable, so large early steps can destabilise training", "To speed up inference", "It replaces weight decay"], 1, "Warmup lets Adam's moment estimates settle before taking full-size steps."),
                q("Your model can't overfit a single batch. What does that mean?", ["You need more data", "There's likely a bug in the model, loss or data pipeline", "The learning rate is fine", "Add dropout"], 1, "Any working model should memorise one batch."),
            ],
            [card("Standard transformer optimizer recipe", "AdamW, weight decay ~0.1, linear warmup then cosine decay, gradient clipping at 1.0, mixed precision."), card("First debugging step when training fails", "Overfit a single batch. If you can't, it's a bug."), card("What does gradient accumulation do?", "Sums gradients over several small batches before stepping, giving a larger effective batch without more memory.")],
        ),
        lesson(
            "Pretrained models and fine-tuning with Hugging Face",
            ["Load a pretrained model and tokenizer", "Fine-tune for classification with the Trainer", "Choose between full fine-tuning, LoRA and feature extraction"],
            """
Training a transformer from scratch needs huge data. In practice you start from a **pretrained** model and adapt it.

Hugging Face pattern:
```python
from transformers import AutoTokenizer, AutoModelForSequenceClassification
tok = AutoTokenizer.from_pretrained("distilbert-base-uncased")
model = AutoModelForSequenceClassification.from_pretrained("distilbert-base-uncased", num_labels=2)
```
The tokenizer must match the model. The classification head is new and randomly initialised, the body is pretrained.

**Ways to adapt, from cheap to expensive**
- **Feature extraction / linear probe**: freeze the model, use its embeddings ([CLS] or mean-pooled), train a small classifier on top. Fast, works with little data.
- **Full fine-tuning**: train all weights with a small learning rate (2e-5 to 5e-5 for BERT-size), 2 to 4 epochs. Best accuracy with enough data, but you store a full copy per task.
- **Parameter-efficient fine-tuning (PEFT)**, especially **LoRA**: freeze the base and learn low-rank updates W + B·A (rank 4 to 64) in the attention projections. Trains under 1% of parameters, so it fits big models on small GPUs; **QLoRA** does it on a 4-bit quantised base.

Watch for **catastrophic forgetting** (too high learning rate), and always compare with a cheap baseline like TF-IDF + logistic regression. If the baseline is within a point or two, the simpler model may be the right production choice.
""",
            ["Tokenizer must match the model", "Linear probe < LoRA < full fine-tune in cost", "BERT-size fine-tuning lr ~2e-5 to 5e-5, 2 to 4 epochs", "Always beat a simple baseline first"],
            [res("Hugging Face: Fine-tuning a pretrained model", "https://huggingface.co/docs/transformers/training", "docs"), res("Hugging Face PEFT: LoRA", "https://huggingface.co/docs/peft/main/en/conceptual_guides/lora", "docs")],
            """
On Colab, fine-tune `distilbert-base-uncased` on the IMDB or SST-2 dataset (a 5k-example subset is fine) with the `Trainer`, 2 epochs, lr 2e-5. Report accuracy and F1. Then train TF-IDF + LogisticRegression on the same subset and compare. Note training time for each.
""",
            [
                q("What does LoRA train?", ["All weights", "Low-rank update matrices added to frozen weights", "Only the embeddings", "Only LayerNorm"], 1, "LoRA freezes W and learns B·A with a small rank."),
                q("Typical learning rate for fully fine-tuning BERT-base:", ["1e-1", "2e-5", "1.0", "1e-9"], 1, "Small learning rates avoid destroying pretrained knowledge."),
                q("You have 300 labelled examples and a big pretrained encoder. Cheapest reasonable start?", ["Train from scratch", "Linear probe on frozen embeddings", "Full fine-tune for 50 epochs", "Pretrain a new tokenizer"], 1, "With very little data, a frozen model plus a small classifier is fast and resists overfitting."),
            ],
            [card("Three ways to adapt a pretrained model", "Linear probe on frozen features; parameter-efficient fine-tuning (LoRA); full fine-tuning."), card("What is catastrophic forgetting?", "Fine-tuning with too high an LR or too long erases general pretrained knowledge."), card("QLoRA", "LoRA adapters trained on top of a 4-bit quantised frozen base model.")],
        ),
        lesson(
            "Transformers for vision: ViT and DETR vs YOLO",
            ["Explain how ViT turns an image into tokens", "Compare ViT and CNN inductive biases", "Contrast DETR-style detection with YOLO"],
            """
**Vision Transformer (ViT)**: cut the image into fixed patches (for example 16×16), flatten each and project it linearly to d_model, add learned position embeddings and a [CLS] token, then run a standard transformer encoder. A 224×224 image gives 14×14 = 196 tokens.

**Inductive bias**: CNNs build in locality and translation equivariance, so they learn well from modest data. ViT has almost none, so it needs large-scale pretraining (or strong augmentation and distillation, as in DeiT) but scales very well. **Swin Transformer** reintroduces locality with windowed attention and a pyramid of resolutions, which suits detection and segmentation. Hybrids and ConvNeXt show CNNs stay competitive.

**Detection**
- **YOLO** (your plate model): a CNN backbone and neck predict boxes densely at many grid positions in one pass, then **NMS** removes duplicates. Very fast, edge-friendly, mature tooling for export.
- **DETR**: a CNN or transformer backbone, then a transformer decoder with a fixed set of learned **object queries**; each query outputs one box or "no object". Training uses **Hungarian matching** between predictions and ground truths, so no NMS is needed. Original DETR trained slowly and struggled with small objects; **Deformable DETR** and **RT-DETR** fix much of that, and RT-DETR targets real-time use.

Interview angle: for a small object like a plate on a phone, say why you'd still choose a YOLO-family model (latency, small-object recall, mature INT8 export), while knowing transformers' strengths (global context, no NMS).
""",
            ["ViT: patches as tokens + position embeddings + encoder", "CNNs have locality bias; ViTs need more data or pretraining", "DETR: object queries + Hungarian matching, no NMS", "YOLO: dense predictions + NMS, fast and edge-friendly"],
            [res("An Image is Worth 16x16 Words (ViT paper, arXiv)", "https://arxiv.org/abs/2010.11929", "article"), res("Ultralytics: RT-DETR", "https://docs.ultralytics.com/models/rtdetr/", "docs")],
            """
In PyTorch, write `patchify(img, patch=16)` that turns a (3, 224, 224) tensor into (196, 768) with `unfold` or `reshape`/`permute`, and check one patch matches a manual slice. Then run a pretrained ViT (`google/vit-base-patch16-224` via the HF `pipeline("image-classification")`) on three car photos and note the top labels.
""",
            [
                q("A 224×224 image with 16×16 patches gives how many patch tokens?", ["16", "196", "224", "50176"], 1, "(224/16)² = 14² = 196."),
                q("Why does DETR not need NMS?", ["It uses anchors", "Hungarian matching trains each object query to predict a unique object", "It only predicts one box", "It uses a larger IoU threshold"], 1, "One-to-one matching discourages duplicate predictions."),
                q("Why do ViTs typically need more training data than CNNs?", ["They have more layers", "They lack built-in locality and translation biases", "They can't use augmentation", "They use smaller images"], 1, "Without those priors, ViT must learn them from data."),
            ],
            [card("How does ViT tokenize an image?", "Split into patches (e.g. 16×16), flatten and linearly project each, add learned position embeddings and a [CLS] token."), card("DETR in one line", "Transformer decoder with learned object queries; Hungarian matching gives a one-to-one assignment, so no NMS."), card("Why YOLO over DETR for plates on Android?", "Lower latency, strong small-object recall, mature INT8/TFLite export and tooling.")],
        ),
        lesson(
            "Fast inference: KV cache, attention cost and quantized LLMs",
            ["Explain and implement a KV cache", "Describe FlashAttention and why it helps", "Know the basics of LLM quantization"],
            """
**Autoregressive generation** produces one token at a time. Naively, each new token reruns attention over the whole sequence, recomputing keys and values for tokens that haven't changed.

**KV cache**: store each layer's K and V for past tokens. For the next token, compute Q, K, V only for the new position, append K and V to the cache, and attend the new Q over all cached K and V. Per-token cost drops from O(T²) to O(T). The price is memory: cache size ≈ 2 × layers × heads × d_head × T × batch × bytes. That's why long contexts and many concurrent users are memory-bound, and why **grouped-query attention (GQA)** and **multi-query attention** share K and V across heads to shrink the cache.

**FlashAttention** computes exact attention in tiles that fit in fast on-chip memory, never writing the full T×T matrix to GPU memory. Same result, much less memory traffic, so faster and able to handle longer sequences. PyTorch's `scaled_dot_product_attention` uses it when it can.

**Quantizing LLMs**: weights stored in 8 or 4 bits (GPTQ, AWQ, bitsandbytes NF4, GGUF for llama.cpp) cut memory 2 to 4× with small quality loss. Your FP16/INT8 work on YOLO is the same idea; the difference is LLMs have activation **outliers**, so methods often quantize weights only or treat outlier channels specially.

Other speed tricks: continuous batching (vLLM), paged KV cache (PagedAttention), speculative decoding.
""",
            ["KV cache turns per-token cost from O(T²) to O(T)", "Cache memory grows with layers × heads × T × batch", "FlashAttention: exact attention, tiled, less memory traffic", "LLM quantization usually targets weights because of activation outliers"],
            [res("Hugging Face: KV cache strategies", "https://huggingface.co/docs/transformers/kv_cache", "docs"), res("FlashAttention paper (arXiv)", "https://arxiv.org/abs/2205.14135", "article")],
            """
Add a KV cache to your tiny GPT's `generate`: keep a list of (K, V) per layer, and on each step feed only the newest token. Verify the generated text is identical to the uncached version with the same seed and greedy decoding, then time both for 500 new tokens.
""",
            [
                q("What does a KV cache store?", ["Past queries", "Past keys and values per layer", "Past logits", "The optimizer state"], 1, "Keys and values of earlier tokens don't change, so they are reused."),
                q("Does FlashAttention approximate attention?", ["Yes, it drops low scores", "No, it computes exact attention with less memory traffic", "Yes, it uses low rank", "It skips the softmax"], 1, "It's an IO-aware exact algorithm."),
                q("Why does grouped-query attention help inference?", ["More heads", "Shares K and V across groups of heads, shrinking the KV cache", "Removes the causal mask", "Increases vocabulary"], 1, "Fewer K/V heads means less cache memory and bandwidth."),
            ],
            [card("KV cache trade-off", "Much faster generation (O(T) per token) for extra memory that grows with sequence length and batch size."), card("FlashAttention", "Exact attention computed in tiles in on-chip SRAM, avoiding materialising the T×T matrix in GPU memory."), card("Why is LLM activation quantization harder?", "A few channels have large outliers, so methods quantize weights only or handle outliers separately.")],
        ),
        lesson(
            "Embeddings, semantic search and RAG basics",
            ["Use sentence embeddings and cosine similarity", "Explain approximate nearest-neighbour search", "Outline a retrieval-augmented generation pipeline and how to evaluate it"],
            """
An **embedding model** maps text (or images) to a vector so that similar meaning gives nearby vectors. Compare with **cosine similarity**; with normalised vectors, cosine equals the dot product.

**Semantic search**: embed your documents once, embed the query, return the top-k most similar. For millions of vectors, exact search is too slow, so use **approximate nearest neighbour (ANN)** indexes: **HNSW** graphs, or **IVF** clustering with **product quantization** (FAISS). Vector databases (pgvector, Qdrant, Milvus, etc.) wrap these with filtering and storage. Combine with keyword search (BM25) in **hybrid search** for names and codes that embeddings blur.

**RAG (retrieval-augmented generation)**:
1. **Ingest**: split documents into **chunks** (a few hundred tokens with some overlap), embed, store with metadata.
2. **Retrieve**: embed the question, get top-k chunks, optionally **re-rank** with a cross-encoder.
3. **Generate**: put the chunks in the LLM prompt and ask it to answer from them and cite them.

Evaluate the parts separately: **retrieval** (recall@k: is the right chunk in the top k?) and **generation** (faithfulness to the retrieved text, answer correctness). Most RAG failures are retrieval failures: bad chunking, wrong k, no hybrid search for exact terms.

**CLIP** does the same for images and text in one space, useful for searching car photos by description.
""",
            ["Cosine similarity on normalised embeddings", "ANN indexes (HNSW, IVF-PQ) for scale", "RAG = chunk, embed, retrieve, re-rank, generate with citations", "Measure retrieval (recall@k) and generation (faithfulness) separately"],
            [res("Sentence Transformers documentation", "https://www.sbert.net/", "docs"), res("FAISS wiki", "https://github.com/facebookresearch/faiss/wiki", "docs")],
            """
Collect 30 to 50 short notes from your learning so far (one paragraph each). Embed them with `sentence-transformers/all-MiniLM-L6-v2`, normalise, and write `search(query, k=3)` using NumPy dot products. Write 10 test questions with the note you expect, and compute recall@3. Then try a FAISS `IndexFlatIP` and confirm identical results.
""",
            [
                q("With L2-normalised vectors, cosine similarity equals:", ["Euclidean distance", "The dot product", "The L1 norm", "Zero"], 1, "cos = a·b / (|a||b|), and the norms are 1."),
                q("A RAG system gives wrong answers. Best first check?", ["Swap the LLM", "Whether the right chunk is retrieved (recall@k)", "Raise temperature", "Add more layers"], 1, "If the answer isn't in the retrieved context, the generator can't use it."),
                q("Why add BM25 to embedding search?", ["It's faster to train", "Exact terms like part numbers or plate codes can be missed by embeddings", "It replaces chunking", "It removes the need for an index"], 1, "Hybrid search covers exact-match cases."),
            ],
            [card("What is HNSW?", "A graph-based approximate nearest-neighbour index: fast, high-recall vector search."), card("Steps of a RAG pipeline", "Chunk and embed documents; retrieve top-k for the query; optionally re-rank; generate an answer grounded in and citing the chunks."), card("How to evaluate RAG", "Retrieval: recall@k / MRR. Generation: faithfulness to context and answer correctness.")],
        ),
        mock(
            "Interview practice: transformers in practice mock",
            "Practical transformer questions: fine-tuning choices, inference speed and vision transformers. Tie answers to your CV projects where you can.",
            [
                "How would you fine-tune a large language model on a single 24 GB GPU?",
                "Explain what a KV cache is and what it costs.",
                "ViT vs CNN: what are the trade-offs? When would you choose each?",
                "How does DETR avoid NMS? Would you use it for plate detection on a phone?",
                "Your transformer's loss isn't decreasing. How do you debug it?",
                "Design a simple semantic search over 1 million product descriptions.",
            ],
            [
                card("Q: Fine-tune an LLM on one 24 GB GPU?", "Use LoRA or QLoRA: freeze a (4-bit) base, train low-rank adapters on attention projections, bf16, gradient checkpointing and accumulation, small LR. Evaluate against the base model and a simple baseline."),
                card("Q: KV cache?", "Stores per-layer keys and values of past tokens so each new token only computes its own Q/K/V; per-token cost O(T) instead of O(T²). Costs memory proportional to layers × heads × head dim × length × batch; GQA reduces it."),
                card("Q: ViT vs CNN?", "CNNs have locality/translation bias, train well on less data and run efficiently on edge. ViTs capture global context and scale with data and pretraining. Pick CNN for small data or edge latency; ViT/Swin with strong pretraining for large-scale accuracy."),
                card("Q: DETR and NMS?", "Learned object queries + Hungarian matching give one prediction per object, so no NMS. For phone plates I'd still pick YOLO for latency, small-object recall and INT8 export maturity, and maybe test RT-DETR."),
                card("Q: Loss not decreasing?", "Check initial loss ≈ ln(V); overfit one batch; verify shifted targets and masks; check train/eval mode and zero_grad; LR range test; watch grad norms; use warmup and clipping."),
                card("Q: Semantic search over 1M items?", "Embed items offline with a sentence model, store in an HNSW/IVF-PQ index, embed queries online, top-k by cosine, hybrid with BM25 for exact terms, re-rank top 50 with a cross-encoder, measure recall@k and latency."),
            ],
            [
                q("Which is the most memory-efficient way to fine-tune a 7B model?", ["Full fine-tuning in fp32", "QLoRA", "Training from scratch", "Linear probe in fp32 on CPU"], 1, "QLoRA keeps the base in 4 bits and trains small adapters."),
                q("A RAG answer cites nothing relevant. Likely cause?", ["Too low temperature", "Retrieval returned the wrong chunks", "Too many attention heads", "Tokenizer mismatch only"], 1, "Retrieval quality limits the whole pipeline."),
                q("What does Swin Transformer add over ViT?", ["Recurrence", "Windowed local attention and multi-scale feature maps", "No position information", "Convolutions only"], 1, "It brings back locality and hierarchy, helpful for dense tasks."),
            ],
            [res("Hugging Face LLM course", "https://huggingface.co/learn/llm-course/chapter1/1", "course")],
        ),
    ],
    "project": {
        "title": "Fine-tune vs baseline: a fair comparison",
        "brief": "Show you can choose the right model, not just the biggest one. Fine-tune a small pretrained transformer and compare it honestly with a classic baseline on the same splits and metrics from Week 2.",
        "steps": [
            "Pick a text classification dataset (SST-2, AG News or a public support-ticket dataset) and fix train, validation and test splits.",
            "Baseline: TF-IDF + LogisticRegression with a small hyperparameter search on validation.",
            "Fine-tune DistilBERT fully, then with LoRA; record accuracy, macro F1, training time and model size.",
            "Measure inference latency per example on CPU for each model.",
            "Do error analysis on 50 test mistakes from the best model.",
            "Write a README with a results table and a recommendation: which model you'd ship and why. Record a 2-minute walkthrough.",
        ],
    },
}
