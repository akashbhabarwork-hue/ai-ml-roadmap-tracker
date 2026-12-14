"""A small GPT: blocks, embeddings and parameter count

Approach:
Pre-norm block: x = x + Attn(LN(x)); x = x + FFN(LN(x)). Normalising before each sub-layer keeps the residual path clean, which trains more stably than post-norm. The FFN expands to 4·d, applies GELU and projects back.
Parameter estimate: per block, attention has 4·d² weights (Q, K, V and output) and the FFN has 8·d² (d→4d→d), so about 12·N·d² for N blocks, plus token embeddings V·d, position embeddings T·d and the LM head d·V. The exact count is a little higher because of biases and LayerNorm weights. With weight tying (the LM head reuses the token embedding) you save V·d.

Expected output:
actual parameters:   826,368
12*N*d^2 + embeddings + head: 819,456 (1.008x)
logits shape: (2, 16, 65)
"""
import math

import torch
import torch.nn as nn

SEED = 0
VOCAB = 65          # Tiny Shakespeare has 65 characters
BLOCK_SIZE = 128
D_MODEL, N_HEADS, N_LAYERS = 128, 4, 4
DROPOUT = 0.1
torch.manual_seed(SEED)


class MultiHeadAttention(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.h, self.dh = h, d // h
        self.qkv, self.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, self.h, self.dh).transpose(1, 2) for t in self.qkv(x).split(C, -1))
        out = nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)
        return self.proj(out.transpose(1, 2).reshape(B, T, C))


class FeedForward(nn.Module):
    def __init__(self, d, dropout):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d), nn.Dropout(dropout))

    def forward(self, x):
        return self.net(x)


class Block(nn.Module):
    def __init__(self, d, h, dropout):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn, self.ff = MultiHeadAttention(d, h), FeedForward(d, dropout)

    def forward(self, x):
        x = x + self.attn(self.ln1(x))
        return x + self.ff(self.ln2(x))


class TinyGPT(nn.Module):
    def __init__(self):
        super().__init__()
        self.tok = nn.Embedding(VOCAB, D_MODEL)
        self.pos = nn.Embedding(BLOCK_SIZE, D_MODEL)
        self.blocks = nn.Sequential(*[Block(D_MODEL, N_HEADS, DROPOUT) for _ in range(N_LAYERS)])
        self.ln_f = nn.LayerNorm(D_MODEL)
        self.head = nn.Linear(D_MODEL, VOCAB, bias=False)

    def forward(self, idx):
        T = idx.size(1)
        x = self.tok(idx) + self.pos(torch.arange(T))
        return self.head(self.ln_f(self.blocks(x)))


model = TinyGPT()
actual = sum(p.numel() for p in model.parameters())
estimate = 12 * N_LAYERS * D_MODEL**2 + VOCAB * D_MODEL + BLOCK_SIZE * D_MODEL + D_MODEL * VOCAB
print(f"actual parameters:   {actual:,}")
print(f"12*N*d^2 + embeddings + head: {estimate:,} ({actual / estimate:.3f}x)")
logits = model(torch.randint(0, VOCAB, (2, 16)))
print("logits shape:", tuple(logits.shape))
