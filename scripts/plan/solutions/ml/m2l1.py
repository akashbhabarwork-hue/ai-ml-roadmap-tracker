"""Precision, recall and F1 by hand and with sklearn

Approach:
By hand: true positives = 80 plates detected, false negatives = 20 missed plates, false positives = 20 detections on non-plates.
- Precision = TP / (TP + FP) = 80 / 100 = 0.80 (of what it flagged, how much was right).
- Recall = TP / (TP + FN) = 80 / 100 = 0.80 (of the real plates, how many it found).
- F1 = 2PR / (P + R) = 0.80.
Then train a classifier and recompute the same three numbers from the confusion matrix. sklearn lays it out as [[TN, FP], [FN, TP]] with class 1 as the positive class. In breast cancer, class 1 is "benign", so that's the positive class here; pass `pos_label=0` if you care about malignant.

Expected output:
by hand: precision 0.80 recall 0.80 F1 0.80
confusion matrix [[TN FP] [FN TP]]:
[[50  3]
 [ 3 87]]
              precision    recall  f1-score   support

           0      0.943     0.943     0.943        53
           1      0.967     0.967     0.967        90

    accuracy                          0.958       143
   macro avg      0.955     0.955     0.955       143
weighted avg      0.958     0.958     0.958       143

formulas: precision 0.967 recall 0.967 F1 0.967
matches sklearn for class 1
"""
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 0
REAL_PLATES, DETECTED, FALSE_ALARMS = 100, 80, 20

tp, fn, fp = DETECTED, REAL_PLATES - DETECTED, FALSE_ALARMS
p, r = tp / (tp + fp), tp / (tp + fn)
print(f"by hand: precision {p:.2f} recall {r:.2f} F1 {2 * p * r / (p + r):.2f}")

X, y = load_breast_cancer(return_X_y=True)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=SEED, stratify=y)
pred = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X_tr, y_tr).predict(X_te)
cm = confusion_matrix(y_te, pred)
print("confusion matrix [[TN FP] [FN TP]]:")
print(cm)
print(classification_report(y_te, pred, digits=3))
(tn, fp), (fn, tp) = cm
p, r = tp / (tp + fp), tp / (tp + fn)
f1 = 2 * p * r / (p + r)
print(f"formulas: precision {p:.3f} recall {r:.3f} F1 {f1:.3f}")
assert abs(p - precision_score(y_te, pred)) < 1e-12
assert abs(r - recall_score(y_te, pred)) < 1e-12
assert abs(f1 - f1_score(y_te, pred)) < 1e-12
print("matches sklearn for class 1")
