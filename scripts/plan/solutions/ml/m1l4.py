"""Logistic regression from scratch with NumPy

Approach:
Model: p = sigmoid(Xw + b). Loss: mean binary cross-entropy. Its gradient is simple: dL/dw = Xᵀ(p − y) / n and dL/db = mean(p − y). Check that analytic gradient against a central-difference numerical gradient on a few weights (relative error should be around 1e-7 or smaller), then train with shuffled mini-batches. Train loss is recorded during training; validation loss is computed forward-only with no updates. The from-scratch model should land within about a point of sklearn's accuracy on the same split.

Expected output:
grad check w[0]: analytic +0.355481 numeric +0.355481 rel err 7.4e-12
grad check w[5]: analytic +0.294549 numeric +0.294549 rel err 1.1e-11
grad check w[10]: analytic +0.266206 numeric +0.266206 rel err 2.2e-11
epoch 10: train loss 0.0864  val loss 0.1194
epoch 20: train loss 0.0710  val loss 0.1047
epoch 30: train loss 0.0641  val loss 0.0985
epoch 40: train loss 0.0600  val loss 0.0953
epoch 50: train loss 0.0573  val loss 0.0931
val accuracy: from scratch 0.965, sklearn 0.958
"""
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

LR = 0.1
EPOCHS = 50
BATCH_SIZE = 32
EPS = 1e-5
SEED = 0
PRINT_EVERY = 10

X, y = load_breast_cancer(return_X_y=True)
X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=0.25, random_state=SEED, stratify=y)
scaler = StandardScaler().fit(X_tr)
X_tr, X_val = scaler.transform(X_tr), scaler.transform(X_val)


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def loss(w, b, X, y):
    p = np.clip(sigmoid(X @ w + b), 1e-12, 1 - 1e-12)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def grads(w, b, X, y):
    err = sigmoid(X @ w + b) - y
    return X.T @ err / len(y), err.mean()


rng = np.random.default_rng(SEED)
w, b = rng.normal(0, 0.01, X.shape[1]), 0.0

# gradient check on a few weights
gw, _ = grads(w, b, X_tr, y_tr)
for i in (0, 5, 10):
    e = np.zeros_like(w); e[i] = EPS
    num = (loss(w + e, b, X_tr, y_tr) - loss(w - e, b, X_tr, y_tr)) / (2 * EPS)
    print(f"grad check w[{i}]: analytic {gw[i]:+.6f} numeric {num:+.6f} rel err {abs(gw[i] - num) / max(1e-12, abs(gw[i]) + abs(num)):.1e}")

for epoch in range(1, EPOCHS + 1):
    order = rng.permutation(len(y_tr))
    for start in range(0, len(order), BATCH_SIZE):
        idx = order[start:start + BATCH_SIZE]
        gw, gb = grads(w, b, X_tr[idx], y_tr[idx])
        w -= LR * gw
        b -= LR * gb
    if epoch % PRINT_EVERY == 0:
        print(f"epoch {epoch:>2}: train loss {loss(w, b, X_tr, y_tr):.4f}  val loss {loss(w, b, X_val, y_val):.4f}")

ours = np.mean((sigmoid(X_val @ w + b) > 0.5) == y_val)
sk = LogisticRegression(max_iter=1000).fit(X_tr, y_tr).score(X_val, y_val)
print(f"val accuracy: from scratch {ours:.3f}, sklearn {sk:.3f}")
