"""FAISS exact, HNSW and IVF: recall@10 against latency

Approach:
No pretrained image or text model can be downloaded on the machine that checked these solutions, so the script uses 10,000 synthetic 128-dimensional "embeddings" drawn from 100 clusters and normalised to unit length (so inner product is cosine similarity). With real data, replace `make_embeddings` with ResNet or MiniLM embeddings, normalised the same way.
- `IndexFlatIP` is exact search and defines the ground truth.
- `IndexHNSWFlat` (M = 32) builds a graph; `efSearch` sets how many candidates each query explores.
- `IndexIVFFlat` (100 lists) clusters the vectors and searches only the `nprobe` nearest clusters. It needs a `train()` step, and it must be built with `METRIC_INNER_PRODUCT` to match the flat index.
Recall@10 is the share of the exact top 10 that each index also returns, averaged over 200 queries. The run shows the expected pattern: recall rises with both knobs. HNSW goes from 0.85 at `efSearch` 16 to 0.99 at 128; IVF goes from 0.66 with 1 probe to 0.96 with 32, because true neighbours often sit in nearby clusters that a single probe misses. Latency per query is printed with `SHOW_TIMES = True` and plotted with `MAKE_PLOT = True` (recall on the y-axis, latency on the x-axis, one line per index); pick the cheapest setting that meets your recall target. Single-threaded FAISS is used so results are repeatable.

Expected output:
flat (exact): recall@10 1.000
hnsw efSearch=16   recall@10 0.846
hnsw efSearch=32   recall@10 0.905
hnsw efSearch=64   recall@10 0.954
hnsw efSearch=128  recall@10 0.987
ivf  nprobe=1      recall@10 0.664
ivf  nprobe=4      recall@10 0.804
ivf  nprobe=16     recall@10 0.911
ivf  nprobe=32     recall@10 0.958
"""
import time

import faiss
import numpy as np

N_ITEMS = 10_000
N_QUERIES = 200
DIM = 128
N_CLUSTERS = 100
NOISE = 2.0                 # large enough that clusters overlap, as real embeddings do
K = 10
HNSW_M = 32
EF_SEARCH = [16, 32, 64, 128]
IVF_LISTS = 100
NPROBE = [1, 4, 16, 32]
SEED = 0
SHOW_TIMES = False
MAKE_PLOT = False

faiss.omp_set_num_threads(1)


def make_embeddings(n, rng, centers):
    x = centers[rng.integers(0, len(centers), n)] + NOISE * rng.normal(size=(n, DIM))
    x = x.astype(np.float32)
    faiss.normalize_L2(x)
    return x


rng = np.random.default_rng(SEED)
centers = rng.normal(size=(N_CLUSTERS, DIM))
items = make_embeddings(N_ITEMS, rng, centers)
queries = make_embeddings(N_QUERIES, rng, centers)

flat = faiss.IndexFlatIP(DIM)
flat.add(items)
_, truth = flat.search(queries, K)


def evaluate(index):
    t = time.perf_counter()
    _, found = index.search(queries, K)
    ms = (time.perf_counter() - t) / N_QUERIES * 1000
    recall = np.mean([len(set(f) & set(g)) / K for f, g in zip(found, truth)])
    return recall, ms


results = {"flat": [evaluate(flat)]}
print(f"flat (exact): recall@{K} {results['flat'][0][0]:.3f}" + (f", {results['flat'][0][1]:.3f} ms/query" if SHOW_TIMES else ""))

hnsw = faiss.IndexHNSWFlat(DIM, HNSW_M, faiss.METRIC_INNER_PRODUCT)
hnsw.add(items)
results["hnsw"] = []
for ef in EF_SEARCH:
    hnsw.hnsw.efSearch = ef
    r, ms = evaluate(hnsw)
    results["hnsw"].append((r, ms))
    print(f"hnsw efSearch={ef:<4} recall@{K} {r:.3f}" + (f", {ms:.3f} ms/query" if SHOW_TIMES else ""))

quantizer = faiss.IndexFlatIP(DIM)
ivf = faiss.IndexIVFFlat(quantizer, DIM, IVF_LISTS, faiss.METRIC_INNER_PRODUCT)
ivf.train(items)
ivf.add(items)
results["ivf"] = []
for nprobe in NPROBE:
    ivf.nprobe = nprobe
    r, ms = evaluate(ivf)
    results["ivf"].append((r, ms))
    print(f"ivf  nprobe={nprobe:<6} recall@{K} {r:.3f}" + (f", {ms:.3f} ms/query" if SHOW_TIMES else ""))

if MAKE_PLOT:
    import matplotlib.pyplot as plt
    for name, pts in results.items():
        plt.plot([ms for _, ms in pts], [r for r, _ in pts], marker="o", label=name)
    plt.xlabel("latency per query (ms)")
    plt.ylabel(f"recall@{K}")
    plt.legend()
    plt.savefig("recall_vs_latency.png", dpi=120)
