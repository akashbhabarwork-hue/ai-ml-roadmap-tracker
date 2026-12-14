from helpers import q, card, res, yt, lc, lesson, mock

WEEK = {
    "title": "Week 2: ML fundamentals II, metrics and evaluation",
    "summary": "Get precision and recall exactly right, pick thresholds on purpose, handle imbalance, and evaluate detectors and segmenters the way interviewers expect (IoU, mAP, Dice). The weekend project evaluates your own detector.",
    "lessons": [
        lesson(
            "Confusion matrix, precision, recall and F1",
            ["Build a confusion matrix and read it", "Define precision and recall without mixing them up", "Choose which one matters for a given product"],
            """
For a binary classifier, every prediction lands in one cell:

| | Predicted positive | Predicted negative |
|---|---|---|
| **Actually positive** | TP | FN |
| **Actually negative** | FP | TN |

- **Precision = TP / (TP + FP)**: of everything I *flagged*, how much was right? It falls when you raise **false alarms**.
- **Recall = TP / (TP + FN)**: of everything that was *really there*, how much did I find? It falls when you **miss** things. Also called sensitivity or true positive rate.
- **F1** = harmonic mean = 2PR / (P + R). It is low if either one is low.

Memory hook: **Precision looks at the Predictions column; Recall looks at the Real row.**

Which matters depends on the cost of each error:
- Cancer screening, fraud detection, a missed car scratch in an inspection: missing is expensive, so favour **recall**.
- Spam filter, auto-charging a parking fine from a plate read: a false alarm hurts a real person, so favour **precision**.

**Accuracy** misleads under imbalance: with 1% positives, predicting "negative" always scores 99% accuracy and 0 recall.

**Specificity** = TN / (TN + FP), the recall of the negative class. Multi-class: report per-class precision and recall, then **macro** average (each class equal) or **weighted**/**micro** average (by support).
""",
            ["Precision = TP/(TP+FP): how many flags were right", "Recall = TP/(TP+FN): how many real ones you found", "F1 is the harmonic mean, so it punishes imbalance between P and R", "Accuracy is misleading on imbalanced data"],
            [res("Precision and recall (Wikipedia)", "https://en.wikipedia.org/wiki/Precision_and_recall"), res("scikit-learn: Classification metrics", "https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics", "docs")],
            """
By hand first: a plate detector sees 100 real plates, detects 80 of them, and also fires on 20 non-plates. Compute precision, recall and F1 on paper. Then train `LogisticRegression` on `load_breast_cancer`, print `confusion_matrix` and `classification_report`, and check that your formulas match sklearn's numbers for the positive class.
""",
            [
                q("100 real plates; detector finds 80 and fires on 20 non-plates. Precision?", ["0.8", "0.2", "0.67", "1.0"], 0, "TP = 80, FP = 20, precision = 80 / 100 = 0.8. Recall is also 80 / 100 = 0.8 here."),
                q("A fraud model catches 90% of fraud but half its alerts are false. Which is which?", ["Precision 0.9, recall 0.5", "Recall 0.9, precision 0.5", "Both 0.9", "Both 0.5"], 1, "Catching 90% of real fraud is recall. Half the alerts being wrong means precision is 0.5."),
                q("For a system that automatically fines drivers from plate reads, which matters most?", ["Recall", "Precision", "Accuracy", "Specificity of the background class only"], 1, "A false positive fines an innocent person, so you want very high precision, even if you miss some plates."),
            ],
            [card("Precision formula and meaning", "TP / (TP + FP). Of what I flagged, how much was right. Hurt by false alarms."), card("Recall formula and meaning", "TP / (TP + FN). Of what really exists, how much I found. Hurt by misses."), card("Why is F1 a harmonic mean?", "So a very low precision or recall drags it down; it can't be rescued by the other being high.")],
            dsa=lc("valid-palindrome", "Valid Palindrome"),
        ),
        lesson(
            "Thresholds, ROC-AUC, PR-AUC and class imbalance",
            ["Explain how the decision threshold trades precision for recall", "Choose between ROC-AUC and PR-AUC", "Handle imbalanced classes"],
            """
Most classifiers output a **score** or probability; the label comes from a **threshold** (0.5 by default, but nothing makes 0.5 right). Lowering it flags more items: recall goes up, precision usually goes down. Pick the threshold from the product need, for example "highest recall with precision ≥ 0.95", using the validation set.

- **ROC curve**: true positive rate (recall) vs false positive rate = FP / (FP + TN) across thresholds. **ROC-AUC** is the probability a random positive scores above a random negative. 0.5 is random.
- **PR curve**: precision vs recall across thresholds. **Average precision (PR-AUC)** summarises it. A random model's PR-AUC equals the positive rate.

Under heavy imbalance (fraud, rare defects), FPR stays tiny even with many false positives, because TN is huge. So ROC-AUC can look great while precision is poor. **Prefer PR-AUC when positives are rare and you care about the positive class.**

Handling imbalance:
1. Use the right metric (PR-AUC, recall at fixed precision, F1) and stratified splits.
2. **Class weights** (`class_weight="balanced"`) or a weighted loss; in detection, **focal loss** down-weights easy negatives.
3. Resampling: undersample the majority or oversample the minority (SMOTE) **only on the training folds**.
4. Tune the threshold rather than trusting 0.5.
5. Get more positive examples if you can; it usually beats tricks.
""",
            ["The threshold is a product decision, tune it on validation data", "ROC-AUC can look great under heavy imbalance; prefer PR-AUC", "Random PR-AUC = positive rate", "Resample only inside training folds"],
            [res("scikit-learn: Precision-recall example", "https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html", "docs"), yt("StatQuest: ROC and AUC clearly explained", "statquest roc and auc clearly explained")],
            """
Create data with `make_classification(n_samples=20000, weights=[0.98, 0.02], random_state=0)`. Train logistic regression with and without `class_weight="balanced"`. For each, report ROC-AUC, average precision, and precision and recall at threshold 0.5. Then use `precision_recall_curve` to find the threshold that gives the highest recall with precision ≥ 0.8.
""",
            [
                q("Positives are 1% of the data. ROC-AUC is 0.97 but precision at your threshold is 0.10. What's going on?", ["The model is perfect", "ROC-AUC hides false positives because true negatives are so many", "Precision is computed wrong", "The threshold is too high"], 1, "With huge TN counts, FPR stays small even with many FPs. PR metrics expose it."),
                q("What PR-AUC would a random classifier get with 5% positives?", ["0.5", "0.05", "0.95", "0"], 1, "A random model's precision equals the base rate at every recall level."),
                q("You lower the threshold from 0.5 to 0.2. Typically:", ["Recall rises, precision falls", "Precision rises, recall falls", "Both rise", "Both fall"], 0, "More items cross the threshold, so you catch more positives and also more false alarms."),
            ],
            [card("When prefer PR-AUC over ROC-AUC?", "When positives are rare and you care about the positive class. ROC-AUC is inflated by the many true negatives."), card("How do you pick a threshold?", "From the product requirement on the validation set, e.g. maximize recall subject to precision >= target, or minimize expected cost."), card("Name four ways to handle imbalance", "Right metric, class weights or focal loss, resampling inside training folds, threshold tuning (plus more positive data).")],
            dsa=lc("two-sum-ii-input-array-is-sorted", "Two Sum II"),
        ),
        lesson(
            "Regression metrics and probability calibration",
            ["Choose between MAE, RMSE and R²", "Explain what a calibrated probability is", "Calibrate a classifier and check it"],
            """
**Regression metrics**
- **MAE**: average absolute error, in the target's units, robust to outliers.
- **RMSE**: square root of mean squared error, also in target units, but punishes large errors more. Use it when big misses are much worse.
- **R²**: share of variance explained compared with predicting the mean. 1 is perfect, 0 is no better than the mean, and it can go negative.
- **MAPE** is easy to explain but blows up near zero targets.

**Calibration** asks: when the model says 0.8, is it right about 80% of the time? Rank metrics like ROC-AUC don't care, but anything that uses the probability does: thresholds tied to cost, combining models, showing confidence to users, or deciding when to send a case to a human.

Check with a **reliability diagram** (`CalibrationDisplay`): bin predictions and plot predicted probability against observed frequency; a calibrated model follows the diagonal. **Brier score** summarises it (lower is better).

Typical behaviour: logistic regression is usually well calibrated; random forests are pulled toward the middle; boosted trees and modern deep nets are often **over-confident**.

Fixes, fitted on held-out data: **Platt scaling** (sigmoid), **isotonic regression** (needs more data), and for neural nets **temperature scaling** (divide logits by one learned T). Detector confidence scores are usually not calibrated probabilities either.
""",
            ["RMSE punishes big errors more than MAE", "R² can be negative", "Calibration = predicted probability matches observed frequency", "Calibrate on held-out data: Platt, isotonic, temperature scaling"],
            [res("scikit-learn: Probability calibration", "https://scikit-learn.org/stable/modules/calibration.html", "docs"), res("scikit-learn: Regression metrics", "https://scikit-learn.org/stable/modules/model_evaluation.html#regression-metrics", "docs")],
            """
Train `GaussianNB`, `RandomForestClassifier` and `LogisticRegression` on `make_classification(n_samples=20000)`. Plot a reliability diagram for each with `CalibrationDisplay.from_estimator` and compute the Brier score. Wrap the worst one in `CalibratedClassifierCV(method="isotonic")` and show the improvement.
""",
            [
                q("Which metric punishes a few very large errors the most?", ["MAE", "RMSE", "Median absolute error", "R² is unaffected"], 1, "Squaring before averaging makes large errors dominate."),
                q("A model's ROC-AUC is 0.95 but its 0.9 predictions are right 60% of the time. It is:", ["Well calibrated", "Over-confident, poorly calibrated", "Under-confident", "Underfitting"], 1, "Good ranking, but probabilities are too high for their actual accuracy."),
                q("What does temperature scaling change?", ["The model's ranking of examples", "The sharpness of the softmax, by dividing logits by T", "The architecture", "The training data"], 1, "Dividing all logits by one scalar keeps the argmax and ranking but softens or sharpens confidence."),
            ],
            [card("MAE vs RMSE", "MAE: average absolute error, robust. RMSE: square-root of mean squared error, punishes large misses more."), card("What does 'calibrated' mean?", "Among predictions with confidence p, about p of them are correct."), card("Three calibration methods", "Platt (sigmoid) scaling, isotonic regression, temperature scaling for neural nets. Fit on held-out data.")],
            dsa=lc("3sum", "3Sum"),
        ),
        lesson(
            "Detection and segmentation metrics: IoU, mAP, Dice",
            ["Compute IoU for two boxes", "Explain how mAP@0.5 and mAP@0.5:0.95 are built", "Explain Dice vs IoU for segmentation"],
            """
**IoU (intersection over union)** = area of overlap / area of union of a predicted and a ground-truth box. A prediction counts as a **true positive** if IoU ≥ a threshold (0.5 is common) with an unmatched ground-truth box of the same class. Each ground truth can be matched once, so duplicate boxes become false positives; that's why **NMS** matters.

**Average precision (AP)** for one class: sort detections by confidence, walk down the list computing precision and recall, and take the area under the (interpolated) precision-recall curve. **mAP** averages AP over classes.
- **mAP@0.5** (PASCAL VOC style): IoU threshold 0.5, forgiving on localization.
- **mAP@0.5:0.95** (COCO style): average of AP at IoU 0.5, 0.55, …, 0.95, so it rewards tight boxes. Ultralytics reports both as `mAP50` and `mAP50-95`.

For a plate reader, tight boxes matter because the crop feeds OCR, so watch mAP50-95, not only mAP50.

**Segmentation**: per-pixel IoU (Jaccard) or **Dice** = 2|A∩B| / (|A| + |B|). Dice equals F1 on pixels and is always ≥ IoU for the same masks. Dice loss helps with small structures like thin scratches. **mIoU** averages IoU over classes. For instance segmentation (your car-damage model), COCO **mask mAP** applies the same AP logic using mask IoU.

Always slice results: small vs large objects, night vs day, angle, plate type. A single mAP hides where the model fails.
""",
            ["IoU = overlap / union; TP if IoU >= threshold", "mAP@0.5:0.95 rewards tight localization", "Dice = 2|A∩B|/(|A|+|B|) = pixel F1, always >= IoU", "Slice metrics by size, lighting and conditions"],
            [res("Ultralytics: YOLO performance metrics explained", "https://docs.ultralytics.com/guides/yolo-performance-metrics/", "docs"), res("Jaccard index (IoU) (Wikipedia)", "https://en.wikipedia.org/wiki/Jaccard_index")],
            """
Write `iou(box_a, box_b)` for `[x1, y1, x2, y2]` boxes in NumPy, then a vectorised version for N×M boxes. Test it on three hand-made pairs, including no overlap and full containment. Then write `average_precision(detections, ground_truths, iou_thr=0.5)` for a single image and class: sort by score, greedily match, build the PR curve and integrate it. Compare with Ultralytics' reported numbers on one validation image if you can.
""",
            [
                q("Box A is 10×10, box B is 10×10, and they overlap in a 5×10 region. IoU?", ["0.5", "0.33", "0.25", "0.67"], 1, "Intersection 50, union 100 + 100 − 50 = 150, IoU = 50/150 ≈ 0.33."),
                q("Your plate model has mAP50 0.95 but mAP50-95 0.55. What does that suggest?", ["It misses many plates", "It finds plates but boxes are loose", "It's overfitting", "The classes are imbalanced"], 1, "High AP at 0.5 but low at strict thresholds means localization is imprecise."),
                q("For the same predicted and true masks, Dice compared with IoU is:", ["Always lower", "Always greater than or equal", "Always equal", "Unrelated"], 1, "Dice = 2·IoU/(1+IoU), which is ≥ IoU for IoU between 0 and 1."),
            ],
            [card("How is a detection counted as a true positive?", "Same class, IoU with an unmatched ground-truth box >= the threshold (e.g. 0.5). Duplicates are false positives."), card("mAP50 vs mAP50-95", "mAP50 uses IoU 0.5 only (lenient). mAP50-95 averages AP over IoU 0.5 to 0.95 in 0.05 steps (rewards tight boxes)."), card("Dice formula", "2|A∩B| / (|A| + |B|). Equivalent to pixel-level F1.")],
            dsa=lc("container-with-most-water", "Container With Most Water"),
        ),
        lesson(
            "Hyperparameter tuning, model selection and error analysis",
            ["Run grid, random and Bayesian-style search sensibly", "Explain nested cross-validation", "Do error analysis that tells you what to fix next"],
            """
**Search strategies**
- **Grid search** tries every combination. Fine for 2 or 3 parameters, wasteful beyond that.
- **Random search** samples combinations; with the same budget it explores important parameters better, because a few parameters usually matter most.
- **Bayesian optimization** (Optuna, scikit-optimize) models which regions look promising and samples there; Optuna also prunes bad trials early.
- Search learning rates and regularization strength on a **log scale**.

**Nested cross-validation**: if you pick hyperparameters with CV and report the same CV score, it's optimistic. Nested CV runs the search in an inner loop and estimates performance in an outer loop. In practice with enough data, use a separate untouched test set instead.

**Error analysis** is where real gains come from. Take 100 validation mistakes and tag each by cause: blur, night, occlusion, unusual plate format, label error, tiny object. Count the tags. The biggest bucket tells you what to fix: collect more night data, augment blur, fix labels, change input resolution. This beats blind tuning, and it makes a strong interview answer because it shows you can prioritise.

Also compare against a **baseline** (majority class, a simple model, the current production model) and check that the gain is bigger than the fold-to-fold noise.
""",
            ["Random search beats grid search for many parameters", "Search learning rate and regularization on a log scale", "Nested CV or an untouched test set for an honest estimate", "Error analysis: tag 100 mistakes, fix the biggest bucket"],
            [res("scikit-learn: Tuning hyperparameters", "https://scikit-learn.org/stable/modules/grid_search.html", "docs"), res("Optuna documentation", "https://optuna.readthedocs.io/en/stable/", "docs")],
            """
On `load_breast_cancer` with `HistGradientBoostingClassifier`, compare `GridSearchCV` (9 combinations) with `RandomizedSearchCV` (20 iterations over `learning_rate` from `loguniform(1e-3, 1)`, `max_leaf_nodes` and `l2_regularization`). Report the best score and time taken. Then list the 20 validation errors with the highest confidence and write down what they have in common.
""",
            [
                q("Why does random search often beat grid search with the same budget?", ["It's always faster", "It tries more distinct values of the few parameters that matter", "It uses gradients", "It avoids overfitting completely"], 1, "Grid search repeats the same few values of each parameter; random search samples many values of each."),
                q("You tune with 5-fold CV and report that same best CV score as final performance. Problem?", ["None", "The estimate is optimistic because you selected on it", "CV can't be used for tuning", "You need 10 folds"], 1, "Choosing the best of many configurations on the same folds biases the score upward. Use nested CV or a held-out test set."),
                q("Error analysis shows 45% of misses are night images. Best next step?", ["Tune the learning rate", "Collect or augment more night data", "Increase epochs", "Switch to ROC-AUC"], 1, "Fix the biggest error bucket with targeted data."),
            ],
            [card("What is nested CV for?", "An unbiased performance estimate when hyperparameters are tuned: inner loop tunes, outer loop evaluates."), card("How do you do error analysis?", "Sample ~100 errors, tag each by cause, count the tags, fix the largest bucket first."), card("Which scale for learning rate search?", "Log scale, e.g. loguniform(1e-5, 1e-1).")],
            dsa=lc("best-time-to-buy-and-sell-stock", "Best Time to Buy and Sell Stock"),
        ),
        mock(
            "Interview practice: metrics and evaluation mock",
            "Precision versus recall (define them from the confusion matrix every time), threshold choice, imbalance, and detection metrics. Use your plate and car-damage models as examples.",
            [
                "Define precision and recall. For a plate-based parking-fine system, which do you optimise and why?",
                "Your fraud model has 0.98 ROC-AUC but users complain about false alerts. Explain.",
                "How would you choose the classification threshold for a production model?",
                "Explain mAP@0.5:0.95. Why might it matter more than mAP@0.5 for plate recognition?",
                "What is the difference between Dice and IoU? Which loss would you use for thin scratches?",
                "How do you handle a dataset with 1% positives?",
                "Tell me about a time error analysis changed what you worked on.",
            ],
            [
                card("Q: Precision vs recall for parking fines?", "Precision = TP/(TP+FP), recall = TP/(TP+FN). For automatic fines, a false positive punishes an innocent driver, so optimise precision (e.g. >= 99%) and send low-confidence reads to human review, accepting lower recall."),
                card("Q: High ROC-AUC, many false alerts?", "With rare positives, FPR stays tiny even with many false positives because true negatives dominate. Look at precision and PR-AUC, and raise the threshold to hit a precision target."),
                card("Q: How to choose a threshold?", "On validation data, from the business cost: maximize recall at a required precision, or minimize expected cost of FP vs FN. Re-check on recent data after deployment."),
                card("Q: mAP@0.5:0.95 and plates?", "AP averaged over IoU 0.5 to 0.95. It rewards tight boxes; for plates the crop feeds OCR, so loose boxes cut characters off even when mAP50 looks great."),
                card("Q: Dice vs IoU?", "Dice = 2|A∩B|/(|A|+|B|), IoU = |A∩B|/|A∪B|; Dice >= IoU. For thin, small structures use Dice loss (or Dice + BCE / focal) because it isn't swamped by background pixels."),
                card("Q: 1% positives?", "Stratified splits, PR-AUC or recall at fixed precision, class weights or focal loss, resampling only on training folds, threshold tuning, and more positive data if possible."),
            ],
            [
                q("A detector's precision is 0.95 and recall 0.60. In plain words:", ["Most detections are right, but it misses 40% of objects", "It finds most objects but many detections are wrong", "It is well calibrated", "Its IoU is 0.6"], 0, "Precision is about the detections made; recall is about the objects that exist."),
                q("Which metric does NOT change when you move the threshold?", ["Precision", "Recall", "ROC-AUC", "F1"], 2, "AUC summarises all thresholds; the others are computed at one threshold."),
                q("Why is accuracy a poor metric at 1% positives?", ["It's too hard to compute", "Predicting all negatives already scores 99%", "It ignores true negatives", "It's not differentiable"], 1, "A useless model looks excellent on accuracy under heavy imbalance."),
            ],
            [res("Google ML Crash Course: Classification", "https://developers.google.com/machine-learning/crash-course/classification", "course")],
        ),
    ],
    "project": {
        "title": "Evaluate my detector honestly",
        "brief": "Write an evaluation report for your YOLO plate detector (or the car-damage model) that a technical manager could act on. It turns this week's metrics into an interview-ready story with your own numbers.",
        "steps": [
            "Freeze a validation set split by video or day so frames don't leak, and note how many images and objects it has.",
            "Report precision, recall, mAP50 and mAP50-95, and plot the precision-recall curve.",
            "Pick an operating confidence threshold from a product rule (for example precision >= 0.97) and justify it in two sentences.",
            "Slice results by object size, day vs night and camera angle (tag a subset by hand if needed). Show a table per slice.",
            "Do error analysis on 100 misses and false positives: tag causes, count them, and propose the top two fixes.",
            "Write it up as a one-page README with the table, plots and recommendations. Record a 2-minute walkthrough in the app.",
        ],
    },
}
