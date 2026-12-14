"""Grid search vs random search, then error analysis

Approach:
Grid search tries every combination of a small grid (9 fits per fold here); random search samples 20 points from distributions, including a log-uniform learning rate, so it covers each parameter's range more densely for the same budget. On a small, easy dataset both reach about the same best CV score; random search earns its keep when only a few of many parameters matter.
For error analysis, use cross-validated probabilities (every row gets a prediction from a model that didn't train on it) and list the errors the model was most confident about. Here almost all confident errors are malignant tumours called benign, and they have a small mean radius (about 11 to 15, well below the malignant median of 17.3): the model leans heavily on size, so small malignant tumours are its blind spot. In a medical setting that's the expensive kind of error, which argues for a lower threshold or a recall target for the malignant class. The time taken depends on your machine, so it's left out of the expected output.

Expected output:
grid (9)    best CV accuracy 0.9771 {'learning_rate': 0.3, 'max_leaf_nodes': 7}
random (20) best CV accuracy 0.9754 {'l2_regularization': 0.3928, 'learning_rate': 0.3223, 'max_leaf_nodes': 12}
13 errors out of 569; most confident ones:
 row      true p(benign) mean radius worst concave pts
 297 malignant     1.000       11.76             0.072
  73 malignant     1.000       13.80             0.138
 135 malignant     1.000       12.77             0.093
  40 malignant     1.000       13.44             0.111
 157    benign     0.003       16.84             0.084
  41 malignant     0.990       10.95             0.142
 385 malignant     0.946       14.60             0.136
  38 malignant     0.939       14.99             0.029
 263 malignant     0.930       15.61             0.086
 379 malignant     0.903       11.08             0.252
 205 malignant     0.855       15.12             0.125
 396    benign     0.233       13.51             0.145
 491    benign     0.431       17.85             0.083
median mean radius: malignant 17.33, benign 12.20
"""
import time

import numpy as np
from scipy.stats import loguniform, randint, uniform
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold, cross_val_predict

SEED = 0
N_ITER = 20
TOP_ERRORS = 20
SHOW_TIMES = False  # set True to print how long each search took

data = load_breast_cancer()
X, y = data.data, data.target
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
base = HistGradientBoostingClassifier(random_state=SEED)

grid = GridSearchCV(base, {"learning_rate": [0.03, 0.1, 0.3], "max_leaf_nodes": [7, 15, 31]}, cv=cv, n_jobs=-1)
rand = RandomizedSearchCV(base, {"learning_rate": loguniform(1e-3, 1), "max_leaf_nodes": randint(4, 64),
                                 "l2_regularization": uniform(0, 1)},
                          n_iter=N_ITER, cv=cv, random_state=SEED, n_jobs=-1)
for name, search in (("grid (9)", grid), (f"random ({N_ITER})", rand)):
    t = time.perf_counter()
    search.fit(X, y)
    took = f" in {time.perf_counter() - t:.1f}s" if SHOW_TIMES else ""
    params = {k: round(float(v), 4) if isinstance(v, float) else int(v) for k, v in search.best_params_.items()}
    print(f"{name:<11} best CV accuracy {search.best_score_:.4f}{took} {params}")

best = rand.best_estimator_ if rand.best_score_ >= grid.best_score_ else grid.best_estimator_
prob = cross_val_predict(best, X, y, cv=cv, method="predict_proba")[:, 1]
pred = (prob >= 0.5).astype(int)
wrong = np.where(pred != y)[0]
confidence = np.abs(prob[wrong] - 0.5)
print(f"{len(wrong)} errors out of {len(y)}; most confident ones:")
print(f"{'row':>4} {'true':>9} {'p(benign)':>9} {'mean radius':>11} {'worst concave pts':>17}")
names = list(data.feature_names)
r_i, c_i = names.index("mean radius"), names.index("worst concave points")
for i in wrong[np.argsort(-confidence)][:TOP_ERRORS]:
    label = data.target_names[y[i]]
    print(f"{i:>4} {label:>9} {prob[i]:>9.3f} {X[i, r_i]:>11.2f} {X[i, c_i]:>17.3f}")
print(f"median mean radius: malignant {np.median(X[y == 0, r_i]):.2f}, benign {np.median(X[y == 1, r_i]):.2f}")
