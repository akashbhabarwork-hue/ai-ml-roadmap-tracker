"""Multi-head attention and sinusoidal position encodings

Approach:
One `Linear(d_model, 3·d_model)` makes Q, K and V in one matmul; split them, then reshape (B, T, d_model) → (B, heads, T, d_head) so each head attends independently over its own slice. Concatenate the heads back to (B, T, d_model) and apply the output projection. The asserts document every shape.
Sinusoidal encodings: PE[pos, 2i] = sin(pos / 10000^(2i/d)), PE[pos, 2i+1] = cos(same). Low dimensions change quickly with position and high ones slowly, like the hands of a clock, so every position gets a unique pattern and relative offsets are a linear function of it. Set `MAKE_PLOT = True` to save the heatmap.

Expected output:
output shape: (2, 10, 64)
PE shape: (100, 64) values in [-1.0, 1.0]
PE[0, :4] = [0.0, 1.0, 0.0, 1.0]
PE[1, :4] = [0.841, 0.54, 0.682, 0.732]
"""
import math

import torch
import torch.nn as nn

SEED = 0
D_MODEL, N_HEADS = 64, 4
BATCH, SEQ = 2, 10
PE_POSITIONS = 100
MAKE_PLOT = False
PLOT_FILE = "positional_encoding.png"
torch.manual_seed(SEED)


class MultiHeadAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int):
        super().__init__()
        assert d_model % n_heads == 0
        self.h, self.d_head = n_heads, d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.proj = nn.Linear(d_model, d_model)

    def forward(self, x, causal: bool = False):
        B, T, C = x.shape
        qkv = self.qkv(x)
        assert qkv.shape == (B, T, 3 * C)
        q, k, v = qkv.split(C, dim=-1)
        q, k, v = (t.view(B, T, self.h, self.d_head).transpose(1, 2) for t in (q, k, v))
        assert q.shape == (B, self.h, T, self.d_head)
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.d_head)
        assert scores.shape == (B, self.h, T, T)
        if causal:
            scores = scores.masked_fill(torch.ones(T, T, dtype=torch.bool).triu(1), float("-inf"))
        out = scores.softmax(-1) @ v
        assert out.shape == (B, self.h, T, self.d_head)
        out = out.transpose(1, 2).contiguous().view(B, T, C)
        return self.proj(out)


def sinusoidal(n_pos: int, d: int) -> torch.Tensor:
    pos = torch.arange(n_pos).unsqueeze(1)
    div = torch.exp(torch.arange(0, d, 2) * (-math.log(10000.0) / d))
    pe = torch.zeros(n_pos, d)
    pe[:, 0::2] = torch.sin(pos * div)
    pe[:, 1::2] = torch.cos(pos * div)
    return pe


mha = MultiHeadAttention(D_MODEL, N_HEADS)
y = mha(torch.randn(BATCH, SEQ, D_MODEL))
print("output shape:", tuple(y.shape))
pe = sinusoidal(PE_POSITIONS, D_MODEL)
print("PE shape:", tuple(pe.shape), "values in", f"[{pe.min():.1f}, {pe.max():.1f}]")
print("PE[0, :4] =", [round(v, 3) for v in pe[0, :4].tolist()])
print("PE[1, :4] =", [round(v, 3) for v in pe[1, :4].tolist()])

if MAKE_PLOT:
    import matplotlib.pyplot as plt
    plt.imshow(pe, aspect="auto", cmap="RdBu")
    plt.xlabel("dimension"); plt.ylabel("position"); plt.colorbar()
    plt.savefig(PLOT_FILE, dpi=120)
