"""Warmup, cosine decay, clipping and the overfit-one-batch check

Approach:
Debug before you tune: if the model can't drive the loss on one fixed batch close to zero, something is broken (wrong targets, a mask bug, a detached graph), and no schedule will save it. Here a single batch goes from about 4.2 (ln 65, a uniform guess) to well under 0.1.
Then train twice with peak learning rate 1e-3 and gradient clipping at 1.0: once with 200 linear warmup steps followed by cosine decay, once with the same cosine decay but no warmup. `LambdaLR` multiplies the base learning rate by the factor your function returns for each step. Warmup matters most for big models and large learning rates, where the first updates (made with noisy Adam statistics) can blow the model into a bad region; on a model this small both runs end close together, and warmup's benefit shows up more as stability than as a lower final loss. Autocast (bf16 or fp16) is turned on only when a GPU is present. Exact numbers vary slightly between machines.

Expected output:
overfit one batch: loss 4.317 -> 0.0137
warmup 200 + cosine    val loss after 600 steps: 2.408
no warmup, cosine      val loss after 600 steps: 2.401
"""
import math
import urllib.request
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

DATA_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
DATA_FILE = Path.home() / ".cache" / "tinyshakespeare.txt"

BLOCK_SIZE, BATCH_SIZE = 64, 32
D_MODEL, N_HEADS, N_LAYERS = 64, 4, 2
PEAK_LR = 1e-3
STEPS = 600
WARMUP_STEPS = 200
MIN_LR_FACTOR = 0.1
CLIP = 1.0
OVERFIT_STEPS = 300
OVERFIT_LR = 3e-3
EVAL_BATCHES = 20
SEED = 0
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

if not DATA_FILE.exists():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(DATA_URL, DATA_FILE)
text = DATA_FILE.read_text(encoding="utf-8")
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
data = torch.tensor([stoi[c] for c in text])
n = int(0.9 * len(data))
train_data, val_data = data[:n], data[n:]


def get_batch(d, gen):
    ix = torch.randint(len(d) - BLOCK_SIZE - 1, (BATCH_SIZE,), generator=gen)
    x = torch.stack([d[i:i + BLOCK_SIZE] for i in ix])
    y = torch.stack([d[i + 1:i + BLOCK_SIZE + 1] for i in ix])
    return x.to(DEVICE), y.to(DEVICE)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(D_MODEL), nn.LayerNorm(D_MODEL)
        self.qkv, self.proj = nn.Linear(D_MODEL, 3 * D_MODEL), nn.Linear(D_MODEL, D_MODEL)
        self.ff = nn.Sequential(nn.Linear(D_MODEL, 4 * D_MODEL), nn.GELU(), nn.Linear(4 * D_MODEL, D_MODEL))

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, N_HEADS, C // N_HEADS).transpose(1, 2) for t in self.qkv(self.ln1(x)).split(C, -1))
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(B, T, C)
        x = x + self.proj(a)
        return x + self.ff(self.ln2(x))


class TinyGPT(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.tok, self.pos = nn.Embedding(vocab, D_MODEL), nn.Embedding(BLOCK_SIZE, D_MODEL)
        self.blocks = nn.Sequential(*[Block() for _ in range(N_LAYERS)])
        self.ln_f, self.head = nn.LayerNorm(D_MODEL), nn.Linear(D_MODEL, vocab)

    def forward(self, idx, targets=None):
        x = self.tok(idx) + self.pos(torch.arange(idx.size(1), device=idx.device))
        logits = self.head(self.ln_f(self.blocks(x)))
        loss = None if targets is None else F.cross_entropy(logits.flatten(0, 1), targets.flatten())
        return logits, loss


def autocast():
    if DEVICE == "cuda":
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        return torch.autocast("cuda", dtype=dtype)
    return torch.autocast("cpu", enabled=False)


def lr_factor(step, warmup):
    if step < warmup:
        return (step + 1) / warmup
    progress = (step - warmup) / max(1, STEPS - warmup)
    return MIN_LR_FACTOR + (1 - MIN_LR_FACTOR) * 0.5 * (1 + math.cos(math.pi * progress))


@torch.no_grad()
def val_loss(model):
    model.eval()
    gen = torch.Generator().manual_seed(123)
    losses = [model(*get_batch(val_data, gen))[1].item() for _ in range(EVAL_BATCHES)]
    model.train()
    return sum(losses) / len(losses)


# 1) can the model memorise one batch?
torch.manual_seed(SEED)
model = TinyGPT(len(chars)).to(DEVICE)
opt = torch.optim.AdamW(model.parameters(), lr=OVERFIT_LR)
xb, yb = get_batch(train_data, torch.Generator().manual_seed(SEED))
for step in range(OVERFIT_STEPS):
    with autocast():
        _, loss = model(xb, yb)
    if step == 0:
        start = loss.item()
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
print(f"overfit one batch: loss {start:.3f} -> {loss.item():.4f}")


# 2) warmup + cosine vs cosine only, same peak LR
def train(warmup):
    torch.manual_seed(SEED)
    model = TinyGPT(len(chars)).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=PEAK_LR, weight_decay=0.1)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: lr_factor(s, warmup))
    gen = torch.Generator().manual_seed(SEED)
    for step in range(STEPS):
        with autocast():
            _, loss = model(*get_batch(train_data, gen))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
        opt.step()
        sched.step()
    return val_loss(model)


for warmup in (WARMUP_STEPS, 0):
    label = f"warmup {warmup} + cosine" if warmup else "no warmup, cosine"
    print(f"{label:<22} val loss after {STEPS} steps: {train(warmup):.3f}")
