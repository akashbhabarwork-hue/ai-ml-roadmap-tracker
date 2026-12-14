"""Imbalanced classes: ROC-AUC, average precision and choosing a threshold

Approach:
With 2% positives, accuracy is useless (always "no" scores 98%). ROC-AUC looks high for both models because true negatives are plentiful; average precision (area under the PR curve) is the honest summary for the rare class. `class_weight="balanced"` gives a similar ROC-AUC (AP even drops a little), but it shifts every predicted probability up, so at the default 0.5 threshold recall jumps from about 0.19 to 0.75 while precision collapses from 0.97 to 0.08. Reweighting mostly moves the threshold; it doesn't make the model better at ranking. The threshold is a business choice, not a model property: use `precision_recall_curve` to pick the lowest threshold whose precision is still ≥ 0.8, which gives the highest recall you can get at that precision.

Expected output:
positives in test: 149 of 6000
plain     ROC-AUC 0.822  AP 0.456  @0.5 precision 0.966 recall 0.188
          best threshold with precision >= 0.8: 0.351 -> precision 0.804 recall 0.302
balanced  ROC-AUC 0.829  AP 0.392  @0.5 precision 0.078 recall 0.752
          best threshold with precision >= 0.8: 0.904 -> precision 0.800 recall 0.215
"""
import numpy as np
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

N_SAMPLES = 20000
WEIGHTS = [0.98, 0.02]
SEED = 0
MIN_PRECISION = 0.8

X, y = make_classification(n_samples=N_SAMPLES, weights=WEIGHTS, random_state=SEED)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)
print(f"positives in test: {y_te.sum()} of {len(y_te)}")

for name, cw in (("plain", None), ("balanced", "balanced")):
    model = LogisticRegression(class_weight=cw, max_iter=1000).fit(X_tr, y_tr)
    prob = model.predict_proba(X_te)[:, 1]
    pred = prob >= 0.5
    print(f"{name:<9} ROC-AUC {roc_auc_score(y_te, prob):.3f}  AP {average_precision_score(y_te, prob):.3f}  "
          f"@0.5 precision {precision_score(y_te, pred, zero_division=0):.3f} recall {recall_score(y_te, pred):.3f}")
    precision, recall, thresholds = precision_recall_curve(y_te, prob)
    ok = np.where(precision[:-1] >= MIN_PRECISION)[0]  # last point has no threshold
    best = ok[np.argmax(recall[ok])]
    print(f"{'':<9} best threshold with precision >= {MIN_PRECISION}: {thresholds[best]:.3f} "
          f"-> precision {precision[best]:.3f} recall {recall[best]:.3f}")
