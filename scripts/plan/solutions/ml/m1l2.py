"""Data leakage: preprocessing outside vs inside the CV loop

Approach:
In setup (a) the scaler and `SelectKBest` see every row, including the rows each CV fold later tests on, so the feature choice already "knows" the test labels. In (b) the Pipeline refits them inside each training fold, so the test fold stays unseen. On breast cancer the two scores come out the same, because the strongest features win in every fold anyway. The second experiment shows the danger: with 60 rows, 5,000 pure-noise features and random labels, (a) reports about 0.92 accuracy while the honest pipeline gives about 0.55, close to the true 0.5. SelectKBest picked the noise features that happened to match the labels, test rows included.
Plate-data leakage: consecutive video frames of the same car are near-duplicates. A random split puts frame 101 in train and frame 102 in validation, so validation measures memory, not generalisation. Split by video, camera or day instead (`GroupKFold` with the video id as the group).

Expected output:
breast cancer: (a) leaky 0.947  (b) pipeline 0.947
pure noise: (a) leaky 0.917  (b) pipeline 0.550
"""
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.feature_selection import SelectKBest
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

K = 5
N_SPLITS = 5
SEED = 0
N_NOISE_ROWS = 60        # second experiment: few rows ...
N_NOISE_FEATURES = 5000  # ... and many pure-noise features

cv = StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)


def compare(X, y, label):
    # (a) leaky: scale and select on all rows, then cross-validate only the model
    X_leaky = SelectKBest(k=K).fit_transform(StandardScaler().fit_transform(X), y)
    leaky = cross_val_score(LogisticRegression(max_iter=1000), X_leaky, y, cv=cv).mean()
    # (b) correct: every step is refit inside each training fold
    pipe = make_pipeline(StandardScaler(), SelectKBest(k=K), LogisticRegression(max_iter=1000))
    clean = cross_val_score(pipe, X, y, cv=cv).mean()
    print(f"{label}: (a) leaky {leaky:.3f}  (b) pipeline {clean:.3f}")


X, y = load_breast_cancer(return_X_y=True)
compare(X, y, "breast cancer")

rng = np.random.default_rng(SEED)
X_noise = rng.normal(size=(N_NOISE_ROWS, N_NOISE_FEATURES))
y_noise = rng.integers(0, 2, N_NOISE_ROWS)  # labels are random, true accuracy is 0.5
compare(X_noise, y_noise, "pure noise")
