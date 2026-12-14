from helpers import q, card, res, yt, lc, lesson, mock

WEEK = {
    "title": "Week 3: Attention and transformers I, build one",
    "summary": "Learn self-attention from first principles and build every piece of a transformer in PyTorch: scaled dot-product attention, multi-head attention, positional encoding and the transformer block. The weekend project trains a tiny GPT.",
    "lessons": [
        lesson(
            "Why attention: from RNNs to soft lookup",
            ["Explain the bottleneck in RNN encoder-decoder models", "Describe attention as a soft dictionary lookup", "Compute attention weights by hand for a toy example"],
            """
RNNs read a sequence one step at a time and squeeze everything into a hidden state. Two problems follow: early tokens fade by the end (long-range dependencies are hard, gradients vanish through time), and you can't parallelise across positions, so training is slow.

In early encoder-decoder translation models, the whole source sentence was compressed into **one vector**, a bottleneck. **Attention** (Bahdanau, 2014) let the decoder look back at *all* encoder states at every step and take a weighted average of them, with weights saying "which source words matter right now".

Think of attention as a **soft dictionary lookup**:
- a **query** (what I'm looking for),
- **keys** (labels on each stored item),
- **values** (the content of each item).

Score each key against the query (for example a dot product), turn scores into weights with **softmax** (positive, sum to 1), and return the weighted sum of values. A normal dictionary returns exactly one value for an exact key match; attention returns a blend, weighted by similarity, and it is differentiable so the model learns what to look for.

**Self-attention** is when queries, keys and values all come from the same sequence: every token looks at every other token in the same sentence. That's the core of the transformer (Vaswani et al., 2017, "Attention Is All You Need"), which drops recurrence entirely. All positions are processed in parallel, and any two tokens are one step apart.
""",
            ["RNN problems: fading long-range memory, no parallelism", "Attention = weighted average of values, weights from query-key similarity", "Softmax makes weights positive and sum to 1", "Self-attention: Q, K, V all come from the same sequence"],
            [res("Jay Alammar: The Illustrated Transformer", "https://jalammar.github.io/illustrated-transformer/"), yt("3Blue1Brown: Attention in transformers, visually explained", "3blue1brown attention in transformers visually explained")],
            """
In NumPy, make 4 token vectors of size 3 by hand (for example "the", "car", "plate", "number"). Use one token as the query and the four as keys and values. Compute dot-product scores, softmax them, and take the weighted sum of values. Change the query and see the weights move. Write one sentence on what the weights mean.
""",
            [
                q("What was the main bottleneck in early RNN encoder-decoder models?", ["Too many parameters", "The whole input compressed into one fixed-size vector", "No activation functions", "Softmax overflow"], 1, "The decoder only saw one summary vector of the source. Attention lets it look at all encoder states."),
                q("In attention, the output for a query is:", ["The value whose key matches exactly", "A weighted sum of values, weighted by query-key similarity", "The sum of all keys", "The query itself"], 1, "It is a soft, differentiable lookup over all values."),
                q("What makes it 'self'-attention?", ["It uses no weights", "Queries, keys and values come from the same sequence", "It only looks at the previous token", "It's applied to images only"], 1, "Every token attends to the other tokens of the same input."),
            ],
            [card("Attention as a dictionary", "Query = what I want, keys = labels, values = content. Output = softmax(similarity(query, keys)) weighted sum of values."), card("Two problems of RNNs that transformers fix", "Long-range dependencies fade (vanishing gradients through time) and steps can't run in parallel."), card("Paper that introduced the transformer", "'Attention Is All You Need', Vaswani et al., 2017.")],
            dsa=lc("longest-substring-without-repeating-characters", "Longest Substring Without Repeating Characters"),
        ),
        lesson(
            "Scaled dot-product self-attention",
            ["Write the attention formula and explain every term", "Explain why we divide by sqrt(d_k)", "Apply causal and padding masks"],
            """
Given input X of shape (T tokens, d_model), learn three matrices and project:
**Q = X·W_q, K = X·W_k, V = X·W_v**.

**Attention(Q, K, V) = softmax(Q·Kᵀ / √d_k) · V**

- Q·Kᵀ is a T×T matrix: row i holds how much token i "matches" each token j.
- **Divide by √d_k**: dot products of d_k-dimensional vectors grow in size with d_k (their variance is about d_k). Large scores push softmax into a near one-hot region where gradients are tiny. Scaling keeps the variance near 1 and training stable.
- **softmax over each row** turns scores into weights that sum to 1.
- Multiply by V: each output row is a mixture of value vectors.

**Masks** are added to scores before softmax as −∞ (or a large negative number), so those positions get weight 0:
- **Causal mask** (decoder, GPT): token i may only attend to positions ≤ i, so the model can't peek at the future when predicting the next token. It's an upper-triangular mask.
- **Padding mask**: ignore pad tokens in a batch of different-length sequences.

Cost: the T×T matrix means **O(T²)** time and memory in sequence length, the main reason long contexts are expensive.

In PyTorch 2, `torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)` does this with fused, memory-efficient kernels (FlashAttention where supported).
""",
            ["softmax(QKᵀ/√d_k)V", "Scale by √d_k so softmax doesn't saturate", "Causal mask: no attending to future tokens", "Cost is O(T²) in sequence length"],
            [res("PyTorch: scaled_dot_product_attention", "https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html", "docs"), res("Attention Is All You Need (arXiv)", "https://arxiv.org/abs/1706.03762", "article")],
            """
In PyTorch, write `attention(q, k, v, mask=None)` from scratch using `@`, `/ math.sqrt(d_k)`, `masked_fill` and `softmax`. Build a causal mask with `torch.tril`. Check your output matches `F.scaled_dot_product_attention(q, k, v, is_causal=True)` with `torch.allclose`. Print the attention weights for a 5-token example and confirm the upper triangle is zero.
""",
            [
                q("Why divide Q·Kᵀ by √d_k?", ["To save memory", "So large dot products don't saturate the softmax and kill gradients", "To make it causal", "To normalize the values"], 1, "Scores grow with dimension; scaling keeps softmax in a range with useful gradients."),
                q("In a GPT-style decoder, what does the causal mask prevent?", ["Attending to padding", "Attending to future tokens", "Attending to itself", "Using positional encodings"], 1, "Each position may only see earlier positions and itself."),
                q("Memory for the attention matrix grows how with sequence length T?", ["O(T)", "O(T log T)", "O(T²)", "O(1)"], 2, "The score matrix is T×T."),
            ],
            [card("Scaled dot-product attention formula", "softmax(Q Kᵀ / √d_k) V"), card("How is a mask applied?", "Add −∞ (or a large negative) to masked scores before softmax, so their weights become 0."), card("Where do Q, K, V come from in self-attention?", "Linear projections of the same input: Q = X W_q, K = X W_k, V = X W_v.")],
            dsa=lc("valid-parentheses", "Valid Parentheses"),
        ),
        lesson(
            "Multi-head attention and positional encoding",
            ["Explain why we use several heads", "Implement multi-head attention with reshapes", "Explain why transformers need position information and the main ways to add it"],
            """
**Multi-head attention** runs h attention operations in parallel, each on a smaller slice: with d_model = 512 and h = 8, each head works in d_k = 64. Each head has its own projections, so heads can specialise, one tracking the previous word, another a subject-verb link, another nearby pixels in an image. Outputs are concatenated and mixed with a final linear layer W_o. Total cost is about the same as one big head.

Implementation pattern: one linear layer makes Q, K and V for all heads, then reshape (B, T, d_model) → (B, h, T, d_k), run attention per head in a batch, transpose back and reshape to (B, T, d_model), then apply W_o.

**Positional information**: attention is **permutation-equivariant**. Shuffle the input tokens and the outputs shuffle the same way; it has no idea of order. So we add position information:
- **Sinusoidal encodings** (original paper): fixed sin and cos waves of different frequencies, added to token embeddings.
- **Learned absolute embeddings** (GPT-2, BERT, ViT): a trainable vector per position, simple, but limited to the trained length.
- **Relative and rotary (RoPE)** (LLaMA and most modern LLMs): rotate Q and K by a position-dependent angle so their dot product depends on relative distance. Extends to longer contexts better.

For your vision work: ViT adds learned position embeddings to image patches, because patches also have no order to the attention layer.
""",
            ["Heads attend in different subspaces and specialise", "Reshape to (B, h, T, d_k), attend, merge, project with W_o", "Attention alone ignores order", "Sinusoidal, learned, or rotary (RoPE) positions"],
            [res("PyTorch: nn.MultiheadAttention", "https://pytorch.org/docs/stable/generated/torch.nn.MultiheadAttention.html", "docs"), res("Dive into Deep Learning: Attention mechanisms and transformers", "https://d2l.ai/chapter_attention-mechanisms-and-transformers/index.html", "book")],
            """
Write a `MultiHeadAttention(nn.Module)` with `d_model` and `n_heads`, one `nn.Linear(d_model, 3 * d_model)` for QKV and one output projection. Assert shapes at every step. Test with a random (2, 10, 64) input and 4 heads. Then build sinusoidal position encodings for 100 positions and 64 dimensions and plot them as a heatmap with matplotlib.
""",
            [
                q("With d_model = 512 and 8 heads, what is d_k per head?", ["512", "64", "8", "4096"], 1, "512 / 8 = 64."),
                q("If you shuffle the input tokens of a transformer without positional encoding, the outputs:", ["Stay identical", "Are shuffled the same way", "Become random", "Raise an error"], 1, "Self-attention is permutation-equivariant, which is why position must be injected."),
                q("Which position method do most modern LLMs use?", ["No position information", "Rotary position embeddings (RoPE)", "One-hot positions", "Sinusoidal only"], 1, "RoPE encodes relative position in the Q·K product."),
            ],
            [card("Why multiple heads?", "Each head attends in its own learned subspace, so different heads capture different relationships, at similar total cost."), card("Why do transformers need positional encoding?", "Self-attention is permutation-equivariant; without position info, word order is invisible."), card("What does RoPE do?", "Rotates Q and K vectors by position-dependent angles so their dot product depends on relative position.")],
            dsa=lc("min-stack", "Min Stack"),
        ),
        lesson(
            "The transformer block and the three architecture families",
            ["Draw a transformer block: attention, feed-forward, residuals, LayerNorm", "Explain pre-norm vs post-norm", "Compare encoder-only, decoder-only and encoder-decoder models"],
            """
A **transformer block** (pre-norm version, used by GPT-2 onward):
```
x = x + MultiHeadAttention(LayerNorm(x))
x = x + FeedForward(LayerNorm(x))
```
- **Residual connections** (the `x +`) let gradients flow straight through deep stacks and let each block learn a small change.
- **LayerNorm** normalises each token's features. **Pre-norm** (before each sub-layer) trains more stably at depth than the original **post-norm**, and needs less learning-rate warmup.
- **Feed-forward network**: two linear layers with a non-linearity (GELU, or SwiGLU in newer models), usually expanding to 4 × d_model and back. It works on each token independently; attention mixes information *between* tokens, the FFN processes it *within* a token. Most parameters live here.
- Dropout after attention and FFN during training.

Stack N blocks, add token + position embeddings at the bottom and a linear "LM head" to vocabulary logits at the top.

**Three families**
- **Encoder-only** (BERT): bidirectional attention, trained with masked-token prediction. Good for classification, embeddings, NER.
- **Decoder-only** (GPT, LLaMA, Claude-style LLMs): causal attention, trained to predict the next token. Good for generation; now used for most tasks.
- **Encoder-decoder** (original Transformer, T5, Whisper): the decoder uses **cross-attention**, where queries come from the decoder and keys and values from the encoder output. Good for translation and speech-to-text.

Parameter count per block is roughly 12·d_model² (4d² for attention projections, 8d² for the FFN).
""",
            ["Block = x + Attn(LN(x)), then x + FFN(LN(x))", "Attention mixes across tokens; FFN works per token", "Pre-norm is more stable than post-norm", "Encoder-only (BERT), decoder-only (GPT), encoder-decoder (T5) with cross-attention"],
            [yt("Andrej Karpathy: Let's build GPT from scratch, in code, spelled out", "andrej karpathy lets build gpt from scratch in code spelled out"), res("Transformer architecture (Wikipedia)", "https://en.wikipedia.org/wiki/Transformer_(deep_learning_architecture)")],
            """
Using yesterday's `MultiHeadAttention`, write `FeedForward` (Linear 4x, GELU, Linear, Dropout) and a pre-norm `Block`. Stack 4 blocks with d_model = 128 and 4 heads, add token and learned position embeddings and an LM head. Count parameters with `sum(p.numel() for p in model.parameters())` and compare with the 12·N·d² estimate plus embeddings.
""",
            [
                q("What is the job of the feed-forward network in a block?", ["Mix information between tokens", "Process each token's features independently", "Add position information", "Normalise the batch"], 1, "Attention mixes across positions; the FFN transforms each position on its own."),
                q("Cross-attention gets its keys and values from:", ["The same decoder sequence", "The encoder's output", "The position encodings", "The LM head"], 1, "In encoder-decoder models, decoder queries attend over encoder outputs."),
                q("Which family is BERT?", ["Decoder-only", "Encoder-only", "Encoder-decoder", "RNN"], 1, "BERT uses bidirectional self-attention with masked-language-model training."),
            ],
            [card("Pre-norm transformer block in two lines", "x = x + Attn(LN(x)); x = x + FFN(LN(x))"), card("Why residual connections?", "Gradients flow directly through deep stacks; each block learns a refinement."), card("Encoder-only vs decoder-only vs encoder-decoder", "BERT: bidirectional, understanding. GPT: causal, generation. T5/Whisper: encoder plus decoder with cross-attention, sequence-to-sequence.")],
            dsa=lc("binary-search", "Binary Search"),
        ),
        lesson(
            "Tokens, embeddings and the training objective",
            ["Explain subword tokenization (BPE)", "Describe next-token prediction with cross-entropy and teacher forcing", "Prepare (input, target) batches for a language model"],
            """
**Tokenization** turns text into integer ids. Characters give a tiny vocabulary but long sequences; whole words give short sequences but a huge vocabulary and unknown words. **Subword** schemes like **BPE** (byte-pair encoding: start from bytes or characters and repeatedly merge the most frequent adjacent pair) and WordPiece/SentencePiece sit in between: common words are one token, rare words split into pieces, nothing is ever unknown. Vocabularies are typically 30k to 200k tokens.

An **embedding** layer is a lookup table, vocab_size × d_model, from id to vector. Many models **tie** the input embedding and the output LM head weights.

**Training a decoder (next-token prediction)**: for a sequence of tokens t₁…t_T, the input is t₁…t_{T−1} and the target is t₂…t_T, shifted by one. With the causal mask, one forward pass gives a prediction at *every* position at once. Loss is **cross-entropy** between predicted logits and the true next token, averaged over positions. This is **teacher forcing**: during training the model always sees the true previous tokens, not its own guesses.

**Perplexity** = exp(average cross-entropy). A model with perplexity 20 is as unsure as choosing uniformly among 20 tokens.

**Generation**: feed the prompt, take the logits at the last position, pick a token (greedy, or sample with **temperature**, **top-k** or **top-p**), append it and repeat.
""",
            ["BPE merges frequent pairs; no unknown words", "Targets are inputs shifted by one", "Cross-entropy at every position in one pass (teacher forcing)", "Perplexity = exp(cross-entropy); sample with temperature, top-k, top-p"],
            [yt("Andrej Karpathy: Let's build the GPT tokenizer", "andrej karpathy lets build the gpt tokenizer"), res("Hugging Face LLM course: Tokenizers", "https://huggingface.co/learn/llm-course/chapter2/4", "course")],
            """
Download Tiny Shakespeare (it's linked from Karpathy's char-rnn repo and nanoGPT). Build a character-level tokenizer with `encode` and `decode`, split 90/10 into train and val, and write `get_batch(split, block_size=64, batch_size=32)` returning `x` and `y = x shifted by one`. Assert that `y[:, :-1] == x[:, 1:]`. You'll use this tomorrow and on Saturday.
""",
            [
                q("For input tokens [A, B, C, D], what are the training targets in next-token prediction?", ["[A, B, C, D]", "[B, C, D, next]", "[D, C, B, A]", "Only D"], 1, "Each position predicts the following token, so targets are shifted by one."),
                q("What is teacher forcing?", ["Training on the teacher model's outputs", "Feeding the true previous tokens during training rather than the model's own predictions", "A learning-rate schedule", "Freezing early layers"], 1, "It lets all positions train in parallel with correct context."),
                q("A model's average cross-entropy is ln(50). Its perplexity is:", ["ln(50)", "50", "1/50", "2.5"], 1, "Perplexity = exp(cross-entropy) = 50."),
            ],
            [card("Why subword tokenization?", "Balances vocabulary size and sequence length, and never produces unknown words: rare words split into known pieces."), card("Perplexity", "exp(average cross-entropy). Lower is better; it's the effective number of choices the model is unsure between."), card("Temperature in sampling", "Divide logits by T before softmax: T<1 sharper and safer, T>1 more random.")],
            dsa=lc("search-in-rotated-sorted-array", "Search in Rotated Sorted Array"),
        ),
        mock(
            "Interview practice: attention and transformers mock",
            "Self-attention was new to you a week ago. The goal today is to explain it clearly from scratch on a whiteboard, including shapes.",
            [
                "Explain self-attention to me as if I know linear algebra but not transformers.",
                "Why do we divide by the square root of d_k?",
                "What's the purpose of multi-head attention?",
                "Why do transformers need positional encodings? Name two kinds.",
                "Compare BERT and GPT: architecture, training objective, typical uses.",
                "What's the time and memory complexity of self-attention and what does that mean in practice?",
                "Walk me through the shapes in a multi-head attention forward pass for batch B, length T, model dim d, h heads.",
            ],
            [
                card("Q: Explain self-attention.", "Each token is projected into a query, key and value. Scores = query·keys, scaled by √d_k and softmaxed into weights; output = weighted sum of values. So every token builds a new representation by gathering information from the tokens most relevant to it."),
                card("Q: Why divide by √d_k?", "Dot products grow with dimension (variance ~ d_k); large scores saturate softmax into near one-hot with vanishing gradients. Scaling keeps variance ~1."),
                card("Q: Why multiple heads?", "Each head projects into a smaller subspace and can learn a different relation (syntax, position, coreference). Concatenate and project with W_o; cost is similar to one big head."),
                card("Q: Why positional encodings?", "Attention is permutation-equivariant, so order is invisible. Add sinusoidal or learned absolute embeddings, or use relative/rotary (RoPE) encodings in Q and K."),
                card("Q: BERT vs GPT?", "BERT: encoder-only, bidirectional, masked-token objective, used for classification and embeddings. GPT: decoder-only, causal mask, next-token objective, used for generation."),
                card("Q: Shapes in MHA?", "x (B,T,d) -> Q,K,V (B,T,d) -> reshape (B,h,T,d/h) -> scores (B,h,T,T) -> softmax · V (B,h,T,d/h) -> transpose and merge (B,T,d) -> W_o (B,T,d)."),
            ],
            [
                q("Score matrix shape per head for one sequence of length T:", ["T × d_k", "T × T", "d_k × d_k", "T × 1"], 1, "Every token scores every token."),
                q("In BERT, a token can attend to:", ["Only earlier tokens", "Tokens on both sides", "Only itself", "Only [CLS]"], 1, "Encoder-only models use bidirectional attention."),
                q("What dominates attention cost for very long inputs?", ["The FFN", "The T×T score matrix", "The embeddings", "LayerNorm"], 1, "Quadratic growth in T makes long contexts expensive."),
            ],
            [res("Jay Alammar: The Illustrated GPT-2", "https://jalammar.github.io/illustrated-gpt2/")],
        ),
    ],
    "project": {
        "title": "Tiny GPT from scratch in PyTorch",
        "brief": "Train a small character-level GPT on Tiny Shakespeare using only the pieces you wrote this week. Being able to say 'I implemented attention myself and here are my loss curves' answers most transformer questions with confidence.",
        "steps": [
            "Reuse your tokenizer, get_batch, MultiHeadAttention and Block. Assemble a GPT with 4 layers, 4 heads, d_model 128, block size 64.",
            "Train with AdamW (lr 3e-4) for a few thousand steps on GPU or Colab; log train and val loss every 200 steps (val forward-only under no_grad).",
            "Write generate(prompt, max_new_tokens, temperature, top_k) and sample text at temperatures 0.5, 1.0 and 1.5.",
            "Ablation: remove positional embeddings, then remove the √d_k scaling, and compare final val loss for each.",
            "Visualise one head's attention weights for a sample line as a heatmap.",
            "Push code, loss plot, samples and ablation table to GitHub with a short README, and record a 2-minute explanation.",
        ],
    },
}
