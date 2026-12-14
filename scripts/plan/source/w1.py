from helpers import q, card, res, yt, lc, lesson, mock

WEEK = {
    "title": "Week 1: ML fundamentals I, generalization",
    "summary": "Fix the foundations interviewers probe first: bias versus variance, how to split and validate data without leakage, regularization, what backprop actually trains on, and when trees beat linear models. Small scikit-learn exercises every day.",
    "lessons": [
        lesson(
            "Bias, variance and the tradeoff",
            ["Define bias and variance precisely and say which one causes underfitting", "Diagnose a model from its training and validation error", "Name two fixes for each problem"],
            """
**Bias** is error from wrong assumptions: the model is too simple to capture the real pattern, so it is wrong in the same way on every training set. High bias means **underfitting**: training error is high *and* validation error is high, and they sit close together.

**Variance** is error from sensitivity to the particular training sample: retrain on a slightly different sample and the predictions change a lot. High variance means **overfitting**: training error is low but validation error is much higher. The gap is the tell.

For squared error, expected test error = bias² + variance + irreducible noise. Making a model more flexible usually lowers bias and raises variance, which is the tradeoff.

| Symptom | Diagnosis | Fixes |
|---|---|---|
| Train high, val high, small gap | High bias | Bigger model, more features, less regularization, train longer |
| Train low, val high, big gap | High variance | More data, augmentation, regularization, simpler model, early stopping |

A memory hook: **bias = "Both bad"** (train and val both bad); **variance = "Very different"** (train and val very different).

Deep nets complicate the classic U-curve (very large models can generalize well again, "double descent"), but in interviews the diagnosis table above is what they want first.
""",
            ["High bias = underfitting: train and val error both high", "High variance = overfitting: big gap between train and val error", "More data helps variance, not bias", "Regularization trades a little bias for less variance"],
            [yt("StatQuest: Machine Learning Fundamentals, Bias and Variance", "statquest bias and variance"), res("Bias-variance tradeoff (Wikipedia)", "https://en.wikipedia.org/wiki/Bias%E2%80%93variance_tradeoff")],
            """
Generate 40 noisy points from y = sin(2πx) + noise. Fit `PolynomialFeatures(degree=d)` + `LinearRegression` for d = 1, 4 and 15, using a `train_test_split`. Print train and validation MSE for each and plot the curves. Write one line per degree: high bias, good fit, or high variance, and why.
""",
            [
                q("A model has 18% training error and 19% validation error on a task where humans get 2%. What is the main problem?", ["High variance", "High bias", "Data leakage", "Irreducible noise"], 1, "Both errors are high and close together, far above human level. That is underfitting, so high bias."),
                q("Which change mainly reduces variance?", ["Adding polynomial features", "Training for more epochs", "Collecting more training data", "Removing L2 regularization"], 2, "More data makes the fit less sensitive to any one sample. The other three all increase model flexibility, which tends to raise variance."),
                q("Training error 1%, validation error 15%. Which fix fits best?", ["Use a bigger network", "Add regularization or data augmentation", "Remove the validation set", "Lower the learning rate only"], 1, "A large gap means overfitting, so regularize, augment or get more data."),
            ],
            [card("High bias: what do train and val errors look like?", "Both high and close together. The model underfits."), card("High variance: what do train and val errors look like?", "Train low, val much higher. The model overfits; the gap is the tell."), card("Decomposition of expected squared error", "Bias² + variance + irreducible noise.")],
            dsa=lc("two-sum", "Two Sum"),
        ),
        lesson(
            "Splits, cross-validation and data leakage",
            ["Explain why you need train, validation and test sets", "Use k-fold and stratified CV correctly", "Spot three common kinds of leakage"],
            """
You hold out data to estimate how the model does on data it has never seen. The **training set** fits parameters, the **validation set** chooses hyperparameters and decides when to stop, and the **test set** is touched once, at the end, to report a number. If you tune on the test set it stops being an honest estimate.

**k-fold cross-validation** splits the data into k parts, trains on k-1 and validates on the remaining one, k times, then averages. It gives a less noisy estimate on small datasets. Use **StratifiedKFold** for classification so each fold keeps the class ratio, **GroupKFold** when samples are grouped (for example many frames from the same video or the same car), and **TimeSeriesSplit** when order matters.

**Leakage** is when information from outside the training data reaches the model, so validation scores look better than reality:
- Preprocessing fitted on all data before splitting (scaler, imputer, feature selection). Fix: put it in a `Pipeline` so it is fitted inside each fold.
- Near-duplicates across splits, such as consecutive video frames of the same plate. Fix: split by group (video, vehicle, day).
- Features that would not exist at prediction time (a "refund_issued" flag when predicting fraud).
- Time leakage: training on the future to predict the past.

Rule of thumb: if a score looks too good, look for leakage before celebrating.
""",
            ["Test set is used once, at the end", "Fit preprocessing inside the CV loop with a Pipeline", "Split by group when samples are correlated", "Too-good scores usually mean leakage"],
            [res("scikit-learn: Cross-validation", "https://scikit-learn.org/stable/modules/cross_validation.html", "docs"), res("scikit-learn: Common pitfalls (data leakage)", "https://scikit-learn.org/stable/common_pitfalls.html", "docs")],
            """
On `load_breast_cancer`, compare two setups with 5-fold `StratifiedKFold`: (a) `StandardScaler` + `SelectKBest(k=5)` fitted on the whole dataset first, then CV on the model; (b) the same steps inside a `Pipeline` passed to `cross_val_score`. Report both mean scores and explain in two sentences why (a) is optimistic. Then think of one way frames from your plate dataset could leak across a random split.
""",
            [
                q("You scale features with StandardScaler on the full dataset, then run 5-fold CV. What's wrong?", ["Nothing, scaling doesn't affect CV", "The validation folds leaked into the scaler's mean and std", "StandardScaler can't be used with CV", "You should use MinMaxScaler instead"], 1, "Statistics from the validation rows were used during fitting. Put the scaler in a Pipeline so it is fitted per fold."),
                q("Your dataset has 50 frames from each of 200 videos. Which splitter fits?", ["KFold with shuffle", "StratifiedKFold", "GroupKFold by video", "LeaveOneOut"], 2, "Frames from the same video are near-duplicates. Grouping by video keeps them on one side of the split."),
                q("What is the validation set for?", ["Reporting the final score", "Choosing hyperparameters and early stopping", "Computing gradients", "Replacing the test set"], 1, "Validation guides choices during development. The test set is only for the final, untouched estimate."),
            ],
            [card("Why put preprocessing in a Pipeline?", "So it is fitted only on each training fold, which prevents leakage from validation data."), card("When do you use GroupKFold?", "When samples are correlated within groups (same video, patient, vehicle), so a group never appears in both train and validation."), card("Name three kinds of data leakage", "Preprocessing fitted on all data; near-duplicates across splits; features unavailable at prediction time (or future data).")],
            dsa=lc("valid-anagram", "Valid Anagram"),
        ),
        lesson(
            "Regularization: L1, L2, early stopping, dropout",
            ["Explain what L1 and L2 penalties do to weights", "Choose between them", "Describe early stopping and dropout"],
            """
**Regularization** adds a constraint so the model can't fit noise. It deliberately adds a little bias to remove a lot of variance.

- **L2 (Ridge, weight decay)** adds λ·Σw² to the loss. It shrinks all weights smoothly toward zero but rarely to exactly zero. Good default when many features each carry a little signal, and it handles correlated features by sharing weight among them.
- **L1 (Lasso)** adds λ·Σ|w|. Its corner at zero pushes many weights to exactly zero, so it also does **feature selection**. With correlated features it tends to keep one and drop the rest.
- **Elastic Net** mixes both.

λ (sklearn's `alpha`, or `C = 1/λ` in LogisticRegression and SVM) controls strength: larger λ means simpler model. **Scale features first**, or the penalty treats features unfairly.

In neural nets:
- **Weight decay** is L2 on weights. With Adam, use **AdamW**, which decouples decay from the adaptive update.
- **Early stopping** watches validation loss and stops when it stops improving, keeping the best checkpoint.
- **Dropout** randomly zeroes activations during training (for example p = 0.1 to 0.5) so units can't co-adapt; it is turned off at inference (`model.eval()`).
- **Data augmentation** is often the strongest regularizer in vision: flips, crops, color jitter, mosaic in YOLO.
""",
            ["L2 shrinks weights; L1 zeroes some out (feature selection)", "Larger lambda = stronger regularization; C is its inverse", "Scale features before penalized models", "Dropout is off at inference; use model.eval()"],
            [res("scikit-learn: Linear models (Ridge, Lasso, ElasticNet)", "https://scikit-learn.org/stable/modules/linear_model.html", "docs"), yt("StatQuest: Ridge vs Lasso regression", "statquest ridge vs lasso regression")],
            """
On `load_diabetes`, fit `Ridge` and `Lasso` (inside a Pipeline with `StandardScaler`) for alpha in `np.logspace(-3, 2, 20)`. Plot each coefficient against alpha for both models. Note at what alpha Lasso starts zeroing features and which features survive longest. Finish with `RidgeCV` or `LassoCV` to pick alpha by CV.
""",
            [
                q("Which penalty can set weights exactly to zero?", ["L2", "L1", "Dropout", "Batch norm"], 1, "The L1 penalty's corner at zero makes exact zeros optimal for weak features."),
                q("In LogisticRegression, you raise C from 1 to 100. What happens?", ["Regularization gets stronger", "Regularization gets weaker", "Nothing", "It switches to L1"], 1, "C is the inverse of the regularization strength, so a larger C means a weaker penalty."),
                q("Why use AdamW instead of Adam with an L2 term?", ["AdamW is faster", "AdamW decouples weight decay from the adaptive gradient scaling", "Adam doesn't support L2", "AdamW removes the need for a learning rate"], 1, "With Adam, an L2 term gets rescaled by the adaptive denominators. AdamW applies decay directly to the weights, which regularizes as intended."),
            ],
            [card("L1 vs L2 in one line each", "L1: sparse weights, built-in feature selection. L2: small, spread-out weights, stable with correlated features."), card("What does early stopping monitor?", "Validation loss (or metric). Stop when it stops improving and keep the best checkpoint."), card("Is dropout active at inference?", "No. model.eval() turns it off (PyTorch scales during training so no rescale is needed at inference).")],
            dsa=lc("contains-duplicate", "Contains Duplicate"),
        ),
        lesson(
            "Gradient descent and backprop: what trains on what",
            ["Walk through one training step from forward pass to weight update", "State which data backprop uses", "Compare batch, mini-batch and stochastic gradient descent"],
            """
One training step on a **mini-batch from the training set**:
1. **Forward pass**: compute predictions and the loss.
2. **Backward pass (backprop)**: apply the chain rule from the loss back through each layer to get ∂loss/∂w for every weight. Autograd stores the intermediate activations from the forward pass to do this.
3. **Update**: the optimizer changes weights, for SGD `w ← w − lr · grad`.

**Backprop and weight updates only ever use training data.** The validation set is only run forward, under `torch.no_grad()` and `model.eval()`, to *measure* generalization. That number drives decisions (early stopping, learning-rate schedules, hyperparameter choice), but no gradient flows from it. If you backprop on validation data, it is no longer validation data.

Variants: **batch GD** uses all data per step (accurate, slow); **SGD** uses one sample (noisy); **mini-batch** (32 to 512) is the practical middle and suits GPUs. The noise in mini-batches even helps escape sharp minima.

Common problems: **vanishing gradients** (deep sigmoid or tanh stacks; fixed with ReLU, residual connections, normalization), **exploding gradients** (fixed with gradient clipping), and a learning rate that is too high (loss diverges) or too low (barely moves).

In PyTorch the loop is `optimizer.zero_grad(); loss.backward(); optimizer.step()`. Forgetting `zero_grad` accumulates gradients across steps.
""",
            ["Backprop uses training mini-batches only", "Validation runs forward only, to measure", "zero_grad, backward, step", "Clip gradients if they explode; residuals help them not vanish"],
            [yt("3Blue1Brown: Backpropagation, step by step", "3blue1brown backpropagation"), res("PyTorch: Automatic differentiation with torch.autograd", "https://pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html", "docs")],
            """
Implement logistic regression with NumPy only: sigmoid, binary cross-entropy, analytic gradient, and a mini-batch gradient descent loop. Check your gradient against a numerical gradient ((f(w+ε) − f(w−ε)) / 2ε) on a few weights. Track train loss every epoch and validation loss forward-only. Compare your accuracy with sklearn's `LogisticRegression` on the same split.
""",
            [
                q("Which data is used to compute gradients during training?", ["Training set", "Validation set", "Test set", "Training and validation together"], 0, "Gradients come only from training batches. Validation is measured forward-only so it stays an unbiased check."),
                q("You forget optimizer.zero_grad() in PyTorch. What happens?", ["Training is faster", "Gradients accumulate across steps and updates become wrong", "Weights never change", "An error is raised"], 1, "PyTorch adds new gradients to the stored ones, so each step uses the sum of all previous gradients."),
                q("Loss jumps to NaN after a few steps. First thing to try?", ["Increase the learning rate", "Lower the learning rate or clip gradients", "Remove the validation set", "Add more layers"], 1, "Divergence usually means steps are too large or gradients explode."),
            ],
            [card("Does backprop ever run on the validation set?", "No. Validation is forward-only (no_grad, eval mode) to measure generalization; it guides early stopping and tuning, never weight updates."), card("Three lines of a PyTorch training step", "optimizer.zero_grad(); loss.backward(); optimizer.step()"), card("Fixes for vanishing gradients", "ReLU-family activations, residual connections, normalization layers, good initialization.")],
            dsa=lc("group-anagrams", "Group Anagrams"),
        ),
        lesson(
            "Linear models, trees and ensembles",
            ["Say when a linear model, a single tree, a random forest or gradient boosting fits best", "Explain bagging vs boosting in terms of bias and variance", "Read feature importance carefully"],
            """
**Linear and logistic regression**: fast, interpretable, strong baselines, need scaled features and engineered interactions. High bias on non-linear problems.

**Decision trees** split on feature thresholds. No scaling needed, handle non-linear interactions, easy to explain, but a deep tree has **high variance**.

**Bagging (Random Forest)** trains many deep trees on bootstrap samples with random feature subsets and averages them. Averaging de-correlated trees **reduces variance**. Robust, few hyperparameters, rarely the best but rarely bad.

**Boosting (Gradient Boosting, XGBoost, LightGBM, sklearn's HistGradientBoosting)** builds shallow trees **sequentially**, each fitting the errors (gradients of the loss) of the ensemble so far. It mainly **reduces bias**. Usually the strongest choice on tabular data, but it can overfit, so tune the learning rate, number of trees (with early stopping), depth and subsampling.

You used XGBoost in your air pollution project: be ready to say why boosting suited it (tabular sensor features, non-linear effects, modest data).

Neural nets win on images, audio and text, where raw inputs need learned features. On typical tabular data, boosted trees are still the default to beat.

Feature importance: impurity-based importance is biased toward high-cardinality features. Prefer **permutation importance** on validation data, or SHAP values.
""",
            ["Random forest = bagging = lowers variance", "Boosting = sequential = lowers bias", "Boosted trees are the tabular default; deep nets for images, text, audio", "Prefer permutation importance or SHAP over impurity importance"],
            [res("scikit-learn: Ensembles (random forests and gradient boosting)", "https://scikit-learn.org/stable/modules/ensemble.html", "docs"), yt("StatQuest: Gradient Boost part 1", "statquest gradient boost part 1 regression main ideas")],
            """
On `load_breast_cancer` (or `fetch_california_housing` for regression), compare `LogisticRegression` (in a scaled Pipeline), `DecisionTreeClassifier`, `RandomForestClassifier` and `HistGradientBoostingClassifier` with 5-fold CV. Record mean and standard deviation. Then compute `permutation_importance` for the best model on a held-out split and list the top 5 features.
""",
            [
                q("Random forest mainly reduces which kind of error?", ["Bias", "Variance", "Irreducible noise", "Label noise"], 1, "Averaging many de-correlated high-variance trees cancels out much of their variance."),
                q("What does each new tree in gradient boosting fit?", ["A random bootstrap sample", "The residual errors (negative gradients) of the current ensemble", "The original labels independently", "The validation set"], 1, "Boosting is sequential: each tree corrects what the ensemble so far gets wrong."),
                q("Which model is usually the strongest starting point on a medium-sized tabular dataset?", ["A deep CNN", "Gradient-boosted trees", "k-nearest neighbours", "A single decision tree"], 1, "Boosted trees handle non-linearities and mixed features well with little preprocessing."),
            ],
            [card("Bagging vs boosting", "Bagging: parallel, independent models averaged, lowers variance (random forest). Boosting: sequential models fixing errors, lowers bias (XGBoost)."), card("Why be careful with impurity-based feature importance?", "It favours high-cardinality features and is computed on training data. Use permutation importance on validation data or SHAP."), card("Key hyperparameters for gradient boosting", "Learning rate, number of trees (with early stopping), max depth or leaves, subsampling, regularization.")],
            dsa=lc("top-k-frequent-elements", "Top K Frequent Elements"),
        ),
        mock(
            "Interview practice: ML fundamentals mock",
            "Bias versus variance (say it the right way round), leakage, regularization, and what backprop trains on. These came up shaky in your last quiz, so answer them slowly and precisely.",
            [
                "Explain bias and variance. How do you tell which one your model has?",
                "Your model has 99% training accuracy and 80% validation accuracy. Walk me through what you'd do.",
                "What is data leakage? Give an example from a computer vision project.",
                "L1 vs L2 regularization: what's the difference and when would you use each?",
                "Walk me through one training step of a neural network. Which data does backprop use?",
                "Why might XGBoost beat a neural network on tabular data?",
                "How would you split a dataset of video frames for training a detector?",
            ],
            [
                card("Q: Explain bias and variance.", "Bias: error from a model too simple to capture the pattern, so train and val are both bad (underfitting). Variance: error from fitting noise in the specific sample, so train is good but val is much worse (overfitting). Compare train vs val error to tell which."),
                card("Q: 99% train, 80% val. What do you do?", "That gap is high variance. First check for leakage or a split mismatch, then add data or augmentation, add regularization (weight decay, dropout), simplify the model, and use early stopping. Re-check with a learning curve."),
                card("Q: Data leakage example in CV?", "Random-splitting consecutive video frames: near-identical frames land in train and val, so val accuracy is inflated. Fix by splitting by video or by day."),
                card("Q: L1 vs L2?", "L1 adds the sum of absolute weights and drives some to zero (sparse, feature selection). L2 adds the sum of squared weights and shrinks all smoothly (stable with correlated features). Both trade a bit of bias for lower variance."),
                card("Q: One training step, and which data does backprop use?", "Forward a training mini-batch, compute loss, backprop gradients with the chain rule, optimizer updates weights. Only training data; validation is forward-only to measure generalization and drive early stopping."),
                card("Q: Why can XGBoost beat a neural net on tabular data?", "Trees handle mixed scales, missing values and sharp non-linear thresholds natively, need less data and tuning, and boosting reduces bias step by step. Neural nets shine when they must learn features from raw signals."),
            ],
            [
                q("In an interview you're told 'train 60%, val 58%, target 90%'. Best first answer?", ["It's overfitting", "It's underfitting: increase capacity or features", "It's data leakage", "Collect more data"], 1, "Both are low and close: high bias. More data rarely fixes underfitting."),
                q("Which statement about the validation set is correct?", ["It is used to compute gradients late in training", "It is used to pick hyperparameters and when to stop", "It should overlap with the test set", "It replaces cross-validation"], 1, "Validation guides choices; it never feeds gradients."),
                q("Which is a sign of leakage?", ["Validation score far above what similar published work achieves", "Training loss decreasing", "A small train-val gap", "Slow training"], 0, "Scores that look too good are the classic signal to check for leakage."),
            ],
            [res("Huyen Chip: Introduction to Machine Learning Interviews (free book)", "https://huyenchip.com/ml-interviews-book/", "book")],
        ),
    ],
    "project": {
        "title": "Learning-curve lab: diagnose and fix a model",
        "brief": "Build a small, honest experiment that shows bias and variance on real data and fixes each. This becomes your go-to interview story for 'how do you diagnose a model'.",
        "steps": [
            "Pick a tabular dataset: your air-pollution sensor data if you still have it, otherwise fetch_california_housing.",
            "Build a scikit-learn Pipeline (imputer, scaler, model) and evaluate with the right splitter (TimeSeriesSplit if the data is time ordered).",
            "Plot learning curves (learning_curve) and validation curves (validation_curve) for a too-simple model, a too-complex model and a tuned one.",
            "Label each plot as high bias, high variance or good fit, and show one fix working for each.",
            "Compare a linear model, random forest and HistGradientBoosting; report mean and std of CV scores in a table.",
            "Write a README with the plots, the table and a five-sentence summary you could say in an interview. Push it to GitHub and record a 2-minute explanation in the app.",
        ],
    },
}
