"""Simulating drift and catching it with PSI and the KS test

Approach:
Digit images and a logistic-regression classifier stand in for plate images and the detector. Half of the validation images are darkened (×0.5) and blurred (Gaussian, sigma 1) to make the drifted set. For each image the script computes three features: mean brightness, Laplacian variance (low means blurry) and the model's confidence (top probability). Each feature on the clean and drifted sets is compared with the training set (the reference) using:
- PSI over 10 quantile bins of the reference. Rule of thumb: below 0.1 stable, 0.1 to 0.2 worth watching, above 0.2 significant.
- The two-sample KS test (scipy `ks_2samp`), reported as the statistic and p-value.
What the run shows: on the clean validation set every PSI is below 0.04 and no KS test is significant. On the drifted set all three features flag drift, each with a PSI above 1 (far over the 0.2 line), and accuracy falls from 0.972 to 0.680. Note that brightness and blur are input features that need no labels, so they warn you before any labels arrive; confidence drift is a useful extra signal because it reflects what the model itself is struggling with.
Five-step feedback loop for the plate model:
1. Log per-image input features (brightness, blur, size of detected plate), the prediction and confidence, with faces blurred and a fixed retention period.
2. Compute PSI and KS daily per camera against the training reference, and alert only when drift lasts more than a couple of days.
3. Send low-confidence images, disagreements between the edge and cloud models, and a small random sample to human review.
4. Add reviewed labels to a versioned dataset (DVC), keeping the golden test set unchanged.
5. Retrain on a schedule or when an alert fires, pass the eval gate (overall and per slice: night, small plates), then canary on a few devices before a full rollout.

Expected output:
clean validation: accuracy 0.972
  brightness            PSI  0.034  KS 0.049 (p=2.4e-01)  ok
  blur (laplacian var)  PSI  0.014  KS 0.032 (p=7.6e-01)  ok
  confidence            PSI  0.016  KS 0.038 (p=5.6e-01)  ok
drifted validation: accuracy 0.680
  brightness            PSI  1.124  KS 0.501 (p=3.6e-99)  DRIFT
  blur (laplacian var)  PSI  1.134  KS 0.500 (p=1.3e-98)  DRIFT
  confidence            PSI  1.118  KS 0.451 (p=1.6e-79)  DRIFT
"""
import numpy as np
from scipy.ndimage import gaussian_filter, laplace
from scipy.stats import ks_2samp
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

SEED = 0
DARKEN = 0.5
BLUR_SIGMA = 1.0
PSI_BINS = 10
PSI_ALERT = 0.2

X, y = load_digits(return_X_y=True)
images = X.reshape(-1, 8, 8) / 16
img_train, img_val, y_train, y_val = train_test_split(images, y, test_size=0.4, random_state=SEED, stratify=y)
model = LogisticRegression(max_iter=3000).fit(img_train.reshape(len(img_train), -1), y_train)

rng = np.random.default_rng(SEED)
drifted = img_val.copy()
which = rng.choice(len(drifted), len(drifted) // 2, replace=False)
for i in which:
    drifted[i] = gaussian_filter(drifted[i] * DARKEN, BLUR_SIGMA)


def features(imgs):
    flat = imgs.reshape(len(imgs), -1)
    return {
        "brightness": imgs.mean(axis=(1, 2)),
        "blur (laplacian var)": np.array([laplace(im).var() for im in imgs]),
        "confidence": model.predict_proba(flat).max(axis=1),
    }


def psi(reference, current, bins=PSI_BINS):
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    ref = np.histogram(reference, edges)[0] / len(reference)
    cur = np.histogram(current, edges)[0] / len(current)
    ref, cur = np.clip(ref, 1e-4, None), np.clip(cur, 1e-4, None)
    return float(np.sum((cur - ref) * np.log(cur / ref)))


reference = features(img_train)
for name, imgs in (("clean validation", img_val), ("drifted validation", drifted)):
    acc = model.score(imgs.reshape(len(imgs), -1), y_val)
    print(f"{name}: accuracy {acc:.3f}")
    for feat, values in features(imgs).items():
        p = psi(reference[feat], values)
        ks = ks_2samp(reference[feat], values)
        flag = "DRIFT" if p > PSI_ALERT or ks.pvalue < 0.01 else "ok"
        print(f"  {feat:<21} PSI {p:6.3f}  KS {ks.statistic:.3f} (p={ks.pvalue:.1e})  {flag}")
