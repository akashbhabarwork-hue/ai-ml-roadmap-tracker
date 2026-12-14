"""KV cache for faster generation

Approach:
Without a cache, each new token reruns attention over the whole prefix, recomputing the keys and values of every earlier token: generating n tokens costs O(n²) token-passes through the model. With a cache, each layer keeps the K and V it already computed; each step feeds only the newest token, computes its q, k and v, appends k and v to the cache, and attends over the cached keys. Same maths, so greedy decoding gives exactly the same text; the cost per step becomes proportional to one token.
The model is trained briefly so the output looks like text, then both generators produce 500 greedy tokens from the same prompt and the token lists are compared. Timing varies by machine, so it's behind `SHOW_TIMES`; on the 4-core CPU these solutions were written on, 500 tokens took about 0.97 s without the cache and 0.32 s with it (3x faster). This model is tiny, so fixed per-step overhead dominates; the gap widens a lot with longer outputs and bigger models. The sample text repeats itself because greedy decoding always picks the single most likely character, which is normal for a small model. The cache's cost is memory: 2 × layers × sequence length × d_model numbers per sequence.

Expected output:
identical output: True
sample: 'ROMEO:\nWher the the the the the the the the the the the the the t\ns that treanal'
"""
import time
import urllib.request
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

DATA_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
DATA_FILE = Path.home() / ".cache" / "tinyshakespeare.txt"

BLOCK_SIZE = 512
D_MODEL, N_HEADS, N_LAYERS = 64, 4, 2
TRAIN_STEPS = 300
TRAIN_BLOCK, BATCH_SIZE, LR = 64, 32, 3e-3
NEW_TOKENS = 500
PROMPT = "ROMEO:"
SEED = 0
SHOW_TIMES = False

if not DATA_FILE.exists():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(DATA_URL, DATA_FILE)
text = DATA_FILE.read_text(encoding="utf-8")
chars = sorted(set(text))
stoi, itos = {c: i for i, c in enumerate(chars)}, dict(enumerate(chars))
data = torch.tensor([stoi[c] for c in text])


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(D_MODEL), nn.LayerNorm(D_MODEL)
        self.qkv, self.proj = nn.Linear(D_MODEL, 3 * D_MODEL), nn.Linear(D_MODEL, D_MODEL)
        self.ff = nn.Sequential(nn.Linear(D_MODEL, 4 * D_MODEL), nn.GELU(), nn.Linear(4 * D_MODEL, D_MODEL))

    def forward(self, x, cache=None):
        """cache: None (full causal pass) or a dict holding this layer's past 'k' and 'v'."""
        B, T, C = x.shape
        q, k, v = (t.view(B, T, N_HEADS, C // N_HEADS).transpose(1, 2) for t in self.qkv(self.ln1(x)).split(C, -1))
        if cache is not None:
            if "k" in cache:
                k = torch.cat([cache["k"], k], dim=2)
                v = torch.cat([cache["v"], v], dim=2)
            cache["k"], cache["v"] = k, v
        # with a cache and T == 1 the new token may attend to everything, so no mask is needed
        causal = cache is None or T > 1
        a = F.scaled_dot_product_attention(q, k, v, is_causal=causal).transpose(1, 2).reshape(B, T, C)
        x = x + self.proj(a)
        return x + self.ff(self.ln2(x))


class TinyGPT(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.tok, self.pos = nn.Embedding(vocab, D_MODEL), nn.Embedding(BLOCK_SIZE, D_MODEL)
        self.blocks = nn.ModuleList([Block() for _ in range(N_LAYERS)])
        self.ln_f, self.head = nn.LayerNorm(D_MODEL), nn.Linear(D_MODEL, vocab)

    def forward(self, idx, caches=None, start=0):
        x = self.tok(idx) + self.pos(torch.arange(start, start + idx.size(1)))
        for i, block in enumerate(self.blocks):
            x = block(x, None if caches is None else caches[i])
        return self.head(self.ln_f(x))


@torch.no_grad()
def generate_plain(model, idx, n):
    for _ in range(n):
        logits = model(idx[:, -BLOCK_SIZE:])
        idx = torch.cat([idx, logits[:, -1].argmax(-1, keepdim=True)], dim=1)
    return idx


@torch.no_grad()
def generate_cached(model, idx, n):
    caches = [{} for _ in model.blocks]
    logits = model(idx, caches, start=0)  # prefill the prompt
    out = idx
    for _ in range(n):
        nxt = logits[:, -1].argmax(-1, keepdim=True)
        out = torch.cat([out, nxt], dim=1)
        logits = model(nxt, caches, start=out.size(1) - 1)  # feed only the newest token
    return out


torch.manual_seed(SEED)
model = TinyGPT(len(chars))
opt = torch.optim.AdamW(model.parameters(), lr=LR)
gen = torch.Generator().manual_seed(SEED)
for _ in range(TRAIN_STEPS):
    ix = torch.randint(len(data) - TRAIN_BLOCK - 1, (BATCH_SIZE,), generator=gen)
    x = torch.stack([data[i:i + TRAIN_BLOCK] for i in ix])
    y = torch.stack([data[i + 1:i + TRAIN_BLOCK + 1] for i in ix])
    loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
    opt.zero_grad(); loss.backward(); opt.step()
model.eval()

prompt = torch.tensor([[stoi[c] for c in PROMPT]])
assert prompt.size(1) + NEW_TOKENS <= BLOCK_SIZE
t0 = time.perf_counter(); a = generate_plain(model, prompt, NEW_TOKENS); t1 = time.perf_counter()
b = generate_cached(model, prompt, NEW_TOKENS); t2 = time.perf_counter()
print("identical output:", torch.equal(a, b))
print("sample:", repr("".join(itos[i] for i in b[0, :80].tolist())))
if SHOW_TIMES:
    print(f"no cache {t1 - t0:.2f}s, KV cache {t2 - t1:.2f}s, speed-up {(t1 - t0) / (t2 - t1):.1f}x")
