"""Negative downsampling and recalibration for CTR

Approach:
The script generates 400,000 impressions with four high-cardinality categorical features (user, ad, site, hour) and a true click probability around 1.5%, hashes them into 2^18 features with `FeatureHasher`, and trains logistic regression (a) on all data and (b) on all clicks plus 10% of non-clicks (w = 0.1).
Calibration ratio = mean predicted CTR / actual CTR on the untouched test set; 1.0 is perfect.
- Model (a) is a little under 1.0 (0.92), because regularisation pulls the weights of rare hashed features toward zero.
- Model (b) predicts about 7.5× too high, because its training data had about 9× more clicks per impression than reality.
- Recalibrating (b) with p' = p / (p + (1 − p) / w) brings the ratio back near 1.0 and lowers its log loss from 0.148 to 0.073, the same as model (a), while training on a tenth of the negatives.
Why it matters: ad auctions multiply predicted CTR by the bid, so a model that over-predicts by 5× overbids by 5×. Ranking quality (AUC) is the same before and after recalibration; only the probabilities change.

Expected output:
actual CTR: train 0.0142, test 0.0150
downsampled training set: 36,031 rows, CTR 0.1259
(a) all data      calibration ratio 0.92, log loss 0.0729, AUC 0.714
(b) downsampled   calibration ratio 7.46, log loss 0.1483, AUC 0.712
(b) recalibrated  calibration ratio 0.90, log loss 0.0730, AUC 0.712
"""
import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score

N = 400_000
N_USERS, N_ADS, N_SITES = 50_000, 2_000, 500
BASE_LOGIT = -4.8                 # about 1% clicks overall
SAMPLE_RATE = 0.10                # keep 10% of negatives
N_HASH = 2 ** 18
SEED = 0

rng = np.random.default_rng(SEED)
user = rng.integers(0, N_USERS, N)
ad = rng.integers(0, N_ADS, N)
site = rng.integers(0, N_SITES, N)
hour = rng.integers(0, 24, N)
ad_effect = rng.normal(0, 0.8, N_ADS)
site_effect = rng.normal(0, 0.6, N_SITES)
user_effect = rng.normal(0, 0.5, N_USERS)
hour_effect = 0.3 * np.sin(np.arange(24) / 24 * 2 * np.pi)
p_true = 1 / (1 + np.exp(-(BASE_LOGIT + ad_effect[ad] + site_effect[site] + user_effect[user] + hour_effect[hour])))
clicks = rng.binomial(1, p_true)

rows = [[f"u={u}", f"a={a}", f"s={s}", f"h={h}", f"a={a}_s={s}"] for u, a, s, h in zip(user, ad, site, hour)]
X = FeatureHasher(n_features=N_HASH, input_type="string").transform(rows)
cut = int(N * 0.8)
X_tr, y_tr, X_te, y_te = X[:cut], clicks[:cut], X[cut:], clicks[cut:]
print(f"actual CTR: train {y_tr.mean():.4f}, test {y_te.mean():.4f}")

full = LogisticRegression(C=0.5, max_iter=2000).fit(X_tr, y_tr)
keep = (y_tr == 1) | (rng.random(len(y_tr)) < SAMPLE_RATE)
down = LogisticRegression(C=0.5, max_iter=2000).fit(X_tr[keep], y_tr[keep])
print(f"downsampled training set: {keep.sum():,} rows, CTR {y_tr[keep].mean():.4f}")


def recalibrate(p, w=SAMPLE_RATE):
    return p / (p + (1 - p) / w)


for name, p in (("(a) all data", full.predict_proba(X_te)[:, 1]),
                ("(b) downsampled", down.predict_proba(X_te)[:, 1]),
                ("(b) recalibrated", recalibrate(down.predict_proba(X_te)[:, 1]))):
    print(f"{name:<17} calibration ratio {p.mean() / y_te.mean():.2f}, log loss {log_loss(y_te, p):.4f}, AUC {roc_auc_score(y_te, p):.3f}")
