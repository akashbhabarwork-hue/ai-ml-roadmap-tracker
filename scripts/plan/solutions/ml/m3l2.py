"""Scaled dot-product attention with a causal mask

Approach:
scores = Q Kᵀ / √d_k. Dividing by √d_k keeps the scores' variance near 1 so softmax doesn't saturate as the head size grows. A causal mask (lower-triangular, from `torch.tril`) sets future positions to −inf before softmax, so their weight becomes exactly 0 and token i only sees tokens 0..i. Compare with PyTorch's fused `F.scaled_dot_product_attention(..., is_causal=True)` using `torch.allclose`. The printed weight matrix has zeros above the diagonal and each row sums to 1.

Expected output:
matches F.scaled_dot_product_attention: True
attention weights, batch 0, head 0:
tensor([[1.00, 0.00, 0.00, 0.00, 0.00],
        [0.61, 0.39, 0.00, 0.00, 0.00],
        [0.63, 0.06, 0.31, 0.00, 0.00],
        [0.53, 0.21, 0.20, 0.06, 0.00],
        [0.27, 0.20, 0.17, 0.27, 0.09]])
upper triangle all zero: True
rows sum to 1: True
"""
import math

import torch
import torch.nn.functional as F

SEED = 0
BATCH, HEADS, SEQ, D_K = 2, 3, 5, 8
torch.manual_seed(SEED)


def attention(q, k, v, mask=None):
    d_k = q.size(-1)
    scores = q @ k.transpose(-2, -1) / math.sqrt(d_k)
    if mask is not None:
        scores = scores.masked_fill(mask == 0, float("-inf"))
    weights = torch.softmax(scores, dim=-1)
    return weights @ v, weights


q, k, v = (torch.randn(BATCH, HEADS, SEQ, D_K) for _ in range(3))
causal = torch.tril(torch.ones(SEQ, SEQ))
out, weights = attention(q, k, v, causal)
ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)
print("matches F.scaled_dot_product_attention:", torch.allclose(out, ref, atol=1e-6))
torch.set_printoptions(precision=2, sci_mode=False)
print("attention weights, batch 0, head 0:")
print(weights[0, 0])
print("upper triangle all zero:", bool((weights[0, 0].triu(diagonal=1) == 0).all()))
print("rows sum to 1:", bool(torch.allclose(weights.sum(-1), torch.ones(BATCH, HEADS, SEQ))))
