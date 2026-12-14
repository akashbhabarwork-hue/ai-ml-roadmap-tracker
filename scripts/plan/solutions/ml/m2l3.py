"""Probability calibration: reliability and Brier score

Approach:
A calibrated model's "0.7" means the event happens about 70% of the time. The Brier score (mean squared error of the probability) rewards both ranking and calibration; lower is better. Here the forest is both the best ranker and close to the diagonal. Logistic regression is usually calibrated on data it can model, but this dataset isn't linearly separable, so its probabilities are off in the middle bins and its Brier score is high. Naive Bayes assumes independent features, which is false here (6 redundant features), so it double-counts evidence: when it says 0.06 the true rate is 0.25. Wrapping the worst model in `CalibratedClassifierCV(method="isotonic")` fits a monotonic mapping on held-out folds and lowers its Brier score without changing its ranking much.
The script prints the binned reliability numbers too, so you can read the diagonal without a plot. Set `MAKE_PLOT = True` to save the reliability diagram.

Expected output:
naive bayes    Brier 0.1981  predicted->observed: 0.06->0.25 0.29->0.41 0.50->0.52 0.70->0.53 0.96->0.86
random forest  Brier 0.0541  predicted->observed: 0.04->0.02 0.29->0.22 0.50->0.50 0.72->0.76 0.95->0.97
logistic       Brier 0.1871  predicted->observed: 0.13->0.25 0.30->0.28 0.49->0.32 0.72->0.77 0.83->0.95
worst: naive bayes; isotonic calibration Brier 0.1981 -> 0.1721
"""
import numpy as np
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.datasets import make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB

N_SAMPLES = 20000
SEED = 0
N_BINS = 5
MAKE_PLOT = False
PLOT_FILE = "reliability.png"

X, y = make_classification(n_samples=N_SAMPLES, n_informative=4, n_redundant=6, random_state=SEED)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=SEED)
models = {
    "naive bayes": GaussianNB(),
    "random forest": RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=-1),
    "logistic": LogisticRegression(max_iter=1000),
}
scores = {}
for name, model in models.items():
    prob = model.fit(X_tr, y_tr).predict_proba(X_te)[:, 1]
    scores[name] = brier_score_loss(y_te, prob)
    frac, mean_pred = calibration_curve(y_te, prob, n_bins=N_BINS)
    pairs = " ".join(f"{m:.2f}->{f:.2f}" for m, f in zip(mean_pred, frac))
    print(f"{name:<14} Brier {scores[name]:.4f}  predicted->observed: {pairs}")

worst = max(scores, key=scores.get)
calibrated = CalibratedClassifierCV(models[worst], method="isotonic", cv=5).fit(X_tr, y_tr)
after = brier_score_loss(y_te, calibrated.predict_proba(X_te)[:, 1])
print(f"worst: {worst}; isotonic calibration Brier {scores[worst]:.4f} -> {after:.4f}")

if MAKE_PLOT:
    import matplotlib.pyplot as plt
    from sklearn.calibration import CalibrationDisplay
    ax = plt.gca()
    for name, model in models.items():
        CalibrationDisplay.from_estimator(model, X_te, y_te, n_bins=10, name=name, ax=ax)
    CalibrationDisplay.from_estimator(calibrated, X_te, y_te, n_bins=10, name=f"{worst} + isotonic", ax=ax)
    plt.savefig(PLOT_FILE, dpi=120)
