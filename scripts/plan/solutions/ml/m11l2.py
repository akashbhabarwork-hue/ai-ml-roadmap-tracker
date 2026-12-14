"""NDCG by hand and a LightGBM lambdarank model

Approach:
NDCG@5 for relevance grades [3, 2, 3, 0, 1] in ranked order, with linear gain (the convention scikit-learn uses):
- DCG = 3/log2(2) + 2/log2(3) + 3/log2(4) + 0/log2(5) + 1/log2(6) = 3 + 1.262 + 1.5 + 0 + 0.387 = 6.149
- Ideal order [3, 3, 2, 1, 0]: IDCG = 3 + 1.893 + 1 + 0.431 + 0 = 6.324
- NDCG@5 = 6.149 / 6.324 = 0.972
`sklearn.metrics.ndcg_score([grades], [scores], k=5)` gives the same number when the scores rank items in that order. Many papers and LightGBM use exponential gain (2^rel − 1) instead, which rewards putting the most relevant items first even more; the script prints both.
For the ranker, the script generates 300 queries with 20 candidate items each. Each item has 5 features; its true relevance (0 to 3) comes from a hidden linear score plus noise, so there is signal to learn. Queries are split 240 for training and 60 held out, and `group=` tells LightGBM how many rows belong to each query, in order. With objective `lambdarank` the held-out NDCG@5 is about 0.88, against about 0.34 for a random order of the same items, so the model learns the ranking well.

Expected output:
NDCG@5 by hand (linear gain): 0.9724
NDCG@5 by hand (exponential gain): 0.9575
sklearn ndcg_score (linear gain): 0.9724
held-out NDCG@5: LGBMRanker 0.878, random order 0.341
"""
import numpy as np
from lightgbm import LGBMRanker
from sklearn.metrics import ndcg_score

GRADES = [3, 2, 3, 0, 1]
N_QUERIES = 300
ITEMS_PER_QUERY = 20
N_FEATURES = 5
TRAIN_QUERIES = 240
K = 5
SEED = 0


def dcg(rels, k, exponential=False):
    rels = np.asarray(rels, dtype=float)[:k]
    gains = 2 ** rels - 1 if exponential else rels
    return float(np.sum(gains / np.log2(np.arange(2, len(rels) + 2))))


for exp in (False, True):
    by_hand = dcg(GRADES, K, exp) / dcg(sorted(GRADES, reverse=True), K, exp)
    print(f"NDCG@{K} by hand ({'exponential' if exp else 'linear'} gain): {by_hand:.4f}")
scores = np.arange(len(GRADES), 0, -1)               # scores that rank the items in the given order
print(f"sklearn ndcg_score (linear gain): {ndcg_score([GRADES], [scores], k=K):.4f}")

rng = np.random.default_rng(SEED)
weights = rng.normal(size=N_FEATURES)
X = rng.normal(size=(N_QUERIES * ITEMS_PER_QUERY, N_FEATURES))
latent = X @ weights + 0.5 * rng.normal(size=len(X))
y = np.digitize(latent, np.quantile(latent, [0.5, 0.75, 0.9]))   # grades 0-3, most items irrelevant
split = TRAIN_QUERIES * ITEMS_PER_QUERY
groups_train = [ITEMS_PER_QUERY] * TRAIN_QUERIES

ranker = LGBMRanker(objective="lambdarank", n_estimators=200, learning_rate=0.05, num_leaves=15,
                    random_state=SEED, verbose=-1)
ranker.fit(X[:split], y[:split], group=groups_train)
pred = ranker.predict(X[split:])

y_test = y[split:].reshape(-1, ITEMS_PER_QUERY)
pred = pred.reshape(-1, ITEMS_PER_QUERY)
random_scores = rng.random(pred.shape)
print(f"held-out NDCG@{K}: LGBMRanker {ndcg_score(y_test, pred, k=K):.3f}, random order {ndcg_score(y_test, random_scores, k=K):.3f}")
