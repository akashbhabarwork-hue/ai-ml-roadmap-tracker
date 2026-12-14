"""Bias and variance with polynomial fits

Approach:
Fit the same data with a model that is too simple, about right, and too flexible, then compare train and validation error.
- Degree 1 is a straight line through a sine wave: both errors are high and close together, so it's high bias (underfitting).
- Degree 4 can bend like one sine period: both errors drop to near the noise level (0.2² = 0.04 variance, so MSE around 0.02 to 0.04 is as good as it gets), so it's a good fit.
- Degree 15 has the lowest train error but its validation error rises above degree 4: it's starting to fit the noise, so it's high variance. With fewer points or more noise the gap gets much bigger.
Set `MAKE_PLOT = True` to save the fitted curves as a PNG.

Expected output:
degree  1: train MSE 0.198  val MSE 0.231  -> high bias: a line can't follow the curve, both errors are high
degree  4: train MSE 0.024  val MSE 0.021  -> good fit: both errors are near the noise level
degree 15: train MSE 0.017  val MSE 0.028  -> high variance: lowest train error, but validation error goes up
"""
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

N_POINTS = 40
NOISE_STD = 0.2
DEGREES = [1, 4, 15]
TEST_SIZE = 0.3
SEED = 42
MAKE_PLOT = False
PLOT_FILE = "bias_variance.png"

rng = np.random.default_rng(SEED)
x = np.sort(rng.uniform(0, 1, N_POINTS))
y = np.sin(2 * np.pi * x) + rng.normal(0, NOISE_STD, N_POINTS)
X = x.reshape(-1, 1)
X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=TEST_SIZE, random_state=SEED)

verdicts = {1: "high bias: a line can't follow the curve, both errors are high",
            4: "good fit: both errors are near the noise level",
            15: "high variance: lowest train error, but validation error goes up"}
models = {}
for d in DEGREES:
    model = make_pipeline(PolynomialFeatures(degree=d), LinearRegression()).fit(X_tr, y_tr)
    models[d] = model
    tr = mean_squared_error(y_tr, model.predict(X_tr))
    val = mean_squared_error(y_val, model.predict(X_val))
    print(f"degree {d:>2}: train MSE {tr:.3f}  val MSE {val:.3f}  -> {verdicts.get(d, '')}")

if MAKE_PLOT:
    import matplotlib.pyplot as plt
    grid = np.linspace(0, 1, 300).reshape(-1, 1)
    plt.scatter(X_tr, y_tr, s=15, label="train")
    plt.scatter(X_val, y_val, s=15, label="val")
    for d, model in models.items():
        plt.plot(grid, np.clip(model.predict(grid), -2, 2), label=f"degree {d}")
    plt.legend()
    plt.savefig(PLOT_FILE, dpi=120)
