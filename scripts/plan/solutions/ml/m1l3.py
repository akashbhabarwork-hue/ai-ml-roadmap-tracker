"""Ridge vs Lasso coefficient paths

Approach:
Scale first (penalties assume features on the same scale), then sweep alpha. Ridge shrinks every coefficient smoothly towards zero but never exactly to zero. Lasso's L1 penalty sets coefficients exactly to zero as alpha grows (a feature can briefly drop out and come back as the others shrink, which is why the count isn't perfectly monotonic). The script prints how many Lasso coefficients are non-zero at each alpha, the first alpha where Lasso drops a feature, the features that survive longest (on diabetes these are `bmi` and `s5`, the strongest predictors), and the alpha that `LassoCV` and `RidgeCV` pick by cross-validation.
Set `MAKE_PLOT = True` to save both coefficient-path plots.

Expected output:
alpha    0.001: Lasso non-zero 10/10
alpha    0.002: Lasso non-zero 10/10
alpha    0.003: Lasso non-zero 10/10
alpha    0.006: Lasso non-zero 10/10
alpha    0.011: Lasso non-zero 10/10
alpha    0.021: Lasso non-zero 10/10
alpha    0.038: Lasso non-zero 10/10
alpha    0.070: Lasso non-zero  9/10
alpha    0.127: Lasso non-zero 10/10
alpha    0.234: Lasso non-zero 10/10
alpha    0.428: Lasso non-zero  8/10
alpha    0.785: Lasso non-zero  8/10
alpha    1.438: Lasso non-zero  7/10
alpha    2.637: Lasso non-zero  7/10
alpha    4.833: Lasso non-zero  5/10
alpha    8.859: Lasso non-zero  4/10
alpha   16.238: Lasso non-zero  3/10
alpha   29.764: Lasso non-zero  2/10
alpha   54.556: Lasso non-zero  0/10
alpha  100.000: Lasso non-zero  0/10
Lasso first zeroes a feature at alpha ~0.070
survive longest: ['bmi', 's5', 'bp']
Ridge |coef| sum at smallest vs largest alpha: 164.5 -> 87.4 (shrinks, none exactly 0)
LassoCV alpha 0.070, RidgeCV alpha 1.438
"""
import warnings

import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.linear_model import Lasso, LassoCV, Ridge, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ALPHAS = np.logspace(-3, 2, 20)
SEED = 0
MAKE_PLOT = False
PLOT_FILE = "coef_paths.png"

warnings.filterwarnings("ignore")
data = load_diabetes()
X, y, names = data.data, data.target, data.feature_names


def path(model_cls):
    coefs = []
    for a in ALPHAS:
        pipe = make_pipeline(StandardScaler(), model_cls(alpha=a, max_iter=10000)).fit(X, y)
        coefs.append(pipe[-1].coef_)
    return np.array(coefs)


ridge, lasso = path(Ridge), path(Lasso)
for a, c in zip(ALPHAS, lasso):
    print(f"alpha {a:8.3f}: Lasso non-zero {np.sum(np.abs(c) > 1e-8):>2}/10")
first_drop = ALPHAS[np.argmax((np.abs(lasso) < 1e-8).any(axis=1))]
print(f"Lasso first zeroes a feature at alpha ~{first_drop:.3f}")
last_alive = (np.abs(lasso) > 1e-8).sum(axis=0)  # how many alphas each feature survives
order = np.argsort(-last_alive, kind="stable")
print("survive longest:", [names[i] for i in order[:3]])
print(f"Ridge |coef| sum at smallest vs largest alpha: {np.abs(ridge[0]).sum():.1f} -> {np.abs(ridge[-1]).sum():.1f} (shrinks, none exactly 0)")

lasso_cv = make_pipeline(StandardScaler(), LassoCV(alphas=ALPHAS, cv=5, max_iter=10000)).fit(X, y)
ridge_cv = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(X, y)
print(f"LassoCV alpha {lasso_cv[-1].alpha_:.3f}, RidgeCV alpha {ridge_cv[-1].alpha_:.3f}")

if MAKE_PLOT:
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, coefs, title in ((axes[0], ridge, "Ridge"), (axes[1], lasso, "Lasso")):
        for i, n in enumerate(names):
            ax.plot(ALPHAS, coefs[:, i], label=n)
        ax.set_xscale("log"); ax.set_title(title); ax.set_xlabel("alpha")
    axes[1].legend(fontsize=7)
    fig.savefig(PLOT_FILE, dpi=120)
