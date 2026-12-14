"""Fraud threshold chosen by expected cost

Approach:
Data: `make_classification` with 200,000 rows and about 0.2% fraud, plus a fake transaction amount (log-normal, median about ₹1,000; frauds skew larger). Rows are treated as time-ordered: the first 70% train the model and the last 30% are the "future" test set, which is how a fraud model is really evaluated.
Cost of a threshold t on the test set: every fraud with score below t is missed and costs its amount; every legitimate transaction with score at or above t is a false decline and costs ₹200. The script scans thresholds from 0.001 to 0.99 and picks the cheapest.
What the run shows: the cost-minimising threshold is 0.01, far below 0.5, because the average missed fraud (about ₹4,600) costs much more than a ₹200 false decline. At that threshold missed fraud falls from about ₹256,000 to ₹162,000 while false declines rise from 111 to 462, and total cost drops by about 9%. In production you'd recompute this on recent data regularly, since fraud amounts and rates shift, and you might send a middle band of scores to manual review instead of declining.
Picking the threshold on the test set itself is optimistic. To report an honest number, choose it on a validation period between training and test, then measure the cost on the test period.

Expected output:
test period: 60,000 transactions, 123 frauds, average fraud amount ₹4,611
threshold 0.5: total ₹278,630 = missed fraud ₹256,430 + 111 false declines x ₹200
best threshold 0.010: total ₹254,492 = missed fraud ₹162,092 + 462 false declines x ₹200
"""
import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import HistGradientBoostingClassifier

N = 200_000
FRAUD_RATE = 0.002
FALSE_DECLINE_COST = 200
TRAIN_SHARE = 0.7
SEED = 0

X, y = make_classification(n_samples=N, n_features=20, n_informative=8, weights=[1 - FRAUD_RATE],
                           flip_y=0, class_sep=1.0, random_state=SEED)
rng = np.random.default_rng(SEED)
amount = np.round(rng.lognormal(mean=np.log(1000), sigma=1.0, size=N) * np.where(y == 1, 3, 1))
X = np.column_stack([X, np.log1p(amount)])

cut = int(N * TRAIN_SHARE)                      # time-based split: earlier rows train, later rows test
model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=SEED)
model.fit(X[:cut], y[:cut])
scores = model.predict_proba(X[cut:])[:, 1]
y_test, amt_test = y[cut:], amount[cut:]
print(f"test period: {len(y_test):,} transactions, {y_test.sum()} frauds, average fraud amount ₹{amt_test[y_test == 1].mean():,.0f}")


def cost(threshold):
    flagged = scores >= threshold
    missed = amt_test[(y_test == 1) & ~flagged].sum()
    declines = ((y_test == 0) & flagged).sum()
    return missed + declines * FALSE_DECLINE_COST, missed, declines


thresholds = np.unique(np.concatenate([np.linspace(0.001, 0.05, 50), np.linspace(0.05, 0.99, 95)]))
best = min(thresholds, key=lambda t: cost(t)[0])
for label, t in (("threshold 0.5", 0.5), (f"best threshold {best:.3f}", best)):
    total, missed, declines = cost(t)
    print(f"{label}: total ₹{total:,.0f} = missed fraud ₹{missed:,.0f} + {declines} false declines x ₹{FALSE_DECLINE_COST}")
