"""Profiling and vectorising pairwise IoU

Approach:
The slow version is two nested Python loops: 2,000 × 2,000 = 4 million calls to a Python function. cProfile shows nearly all the time inside `iou_scalar` and the built-in `min`/`max` calls it makes: the cost is per-call interpreter overhead, not the arithmetic. The vectorised version broadcasts (N, 1, 4) against (1, M, 4) and computes all 4 million IoUs with a handful of array operations in C.
Measured on the machine these solutions were written on: about 10 s for the loops (with the profiler on, which roughly doubles their time) versus 0.13 s for NumPy, about 80x faster (yours will differ; the script prints its own numbers). `np.allclose` confirms both agree.
Memory: the vectorised version builds several N×M temporaries (each 2000×2000 float64 array is 32 MB). tracemalloc showed a peak of 160 MB for float64 inputs and 80 MB for float32, exactly half. For bigger N, process the boxes in chunks of rows to cap memory.
"""
import cProfile
import io
import pstats
import time
import tracemalloc

import numpy as np

N = 2000
SEED = 0
TOP_FUNCTIONS = 5


def make_boxes(n, rng):
    xy = rng.uniform(0, 1000, (n, 2))
    wh = rng.uniform(5, 100, (n, 2))
    return np.hstack([xy, xy + wh])


def iou_scalar(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)


def pairwise_loops(A, B):
    A, B = A.tolist(), B.tolist()
    return [[iou_scalar(a, b) for b in B] for a in A]


def pairwise_numpy(A, B):
    a, b = A[:, None, :], B[None, :, :]
    w = np.clip(np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0]), 0, None)
    h = np.clip(np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1]), 0, None)
    inter = w * h
    area_a = (A[:, 2] - A[:, 0]) * (A[:, 3] - A[:, 1])
    area_b = (B[:, 2] - B[:, 0]) * (B[:, 3] - B[:, 1])
    return inter / (area_a[:, None] + area_b[None, :] - inter)


rng = np.random.default_rng(SEED)
A, B = make_boxes(N, rng), make_boxes(N, rng)

profiler = cProfile.Profile()
t = time.perf_counter()
profiler.enable()
slow = np.array(pairwise_loops(A, B))
profiler.disable()
t_slow = time.perf_counter() - t
out = io.StringIO()
pstats.Stats(profiler, stream=out).sort_stats("tottime").print_stats(TOP_FUNCTIONS)
print("\n".join(line for line in out.getvalue().splitlines() if line.strip())[:1500])

t = time.perf_counter()
fast = pairwise_numpy(A, B)
t_fast = time.perf_counter() - t
print(f"loops (with profiler on) {t_slow:.2f}s, numpy {t_fast:.3f}s, speed-up {t_slow / t_fast:.0f}x, "
      f"allclose: {np.allclose(slow, fast)}")

for dtype in (np.float64, np.float32):
    a, b = A.astype(dtype), B.astype(dtype)
    tracemalloc.start()
    pairwise_numpy(a, b)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{np.dtype(dtype).name}: peak {peak / 1e6:.0f} MB")
