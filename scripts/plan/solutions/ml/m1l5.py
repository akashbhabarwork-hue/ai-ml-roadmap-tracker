"""Comparing linear models, a tree and ensembles

Approach:
Use the same 5-fold `StratifiedKFold` for every model so the scores are comparable, and report mean ± std (the std tells you whether a gap is real). On breast cancer the scaled logistic regression wins (about 0.98), gradient boosting and the forest follow, and a single tree is clearly lower and noisier (high variance). A simple linear model winning is common on small, clean tabular data. Then refit the best model on a train split and run `permutation_importance` on the held-out split: it measures how much the score drops when one feature is shuffled, which is more honest than impurity-based importance. The drops are small (about 0.01) because many features are strongly correlated and can stand in for each other, so a low score doesn't always mean a feature is useless.

Expected output:
logistic (scaled)        0.979 ± 0.014
decision tree            0.926 ± 0.022
random forest            0.958 ± 0.017
hist gradient boosting   0.970 ± 0.012
best: logistic (scaled); top 5 features by permutation importance:
  radius error           0.0140
  mean concave points    0.0119
  worst texture          0.0091
  mean concavity         0.0084
  worst smoothness       0.0084
"""
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

SEED = 0
N_SPLITS = 5
N_REPEATS = 10
TOP_K = 5

data = load_breast_cancer()
X, y = data.data, data.target
models = {
    "logistic (scaled)": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "decision tree": DecisionTreeClassifier(random_state=SEED),
    "random forest": RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=-1),
    "hist gradient boosting": HistGradientBoostingClassifier(random_state=SEED),
}
cv = StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)
means = {}
for name, model in models.items():
    s = cross_val_score(model, X, y, cv=cv)
    means[name] = s.mean()
    print(f"{name:<24} {s.mean():.3f} ± {s.std():.3f}")

best = max(means, key=means.get)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=SEED, stratify=y)
fitted = models[best].fit(X_tr, y_tr)
imp = permutation_importance(fitted, X_te, y_te, n_repeats=N_REPEATS, random_state=SEED)
print(f"best: {best}; top {TOP_K} features by permutation importance:")
for i in np.argsort(-imp.importances_mean)[:TOP_K]:
    print(f"  {data.feature_names[i]:<22} {imp.importances_mean[i]:.4f}")
