"""Model card for the plate detector and a SHAP explanation

Approach:
Model card (one page, fill the brackets with your measured numbers):
- Model: plate detector, YOLO [variant], version [x], trained [date], owner [team].
- Intended use: locating number plates in images from [parking enforcement / fixed cameras / phone app] so a downstream OCR can read them. Decisions affecting people (fines) are reviewed by a person.
- Out of scope: identifying people, tracking individuals across locations, use on video streams it wasn't validated on, any automatic penalty without human review.
- Training data: [N] images from [sources, cities], [dates], day and night, [plate types]; labelled with [guideline]; split by camera or location to avoid leakage.
- Metrics overall: mAP50 [x], mAP50-95 [y], recall at the operating threshold [z].
- Metrics by slice: day [ ] / night [ ]; standard / two-line / commercial plates [ ]; distance under 5 m / 5 to 15 m / over 15 m [ ]. Highlight the worst slice.
- Known limitations: lower recall on small and distant plates, heavy rain and glare, dirty or damaged plates, plate styles not in the training data; INT8 version loses [ ] mAP on night images.
- Privacy: faces and unrelated plates blurred in stored images; crops kept [N] days then deleted; access limited to [roles]; no data used for training without [consent or policy].
- Reporting errors: [email or form]; every reported error is reviewed and added to the evaluation set.

SHAP on the Week 1 model (scaled logistic regression on breast cancer): `shap.LinearExplainer` gives each feature's contribution to one prediction in log-odds, relative to the average prediction over the training data; the contributions plus the base value add up exactly to the model's output, which the script checks. The script then writes the top three contributions in plain words, which is how you'd explain one prediction to a non-technical person: which measurements pushed the prediction toward "malignant" or "benign", and how strongly. For a tree model use `shap.TreeExplainer` the same way. Needs `pip install shap`.

Expected output:
case 3: predicted benign with probability 0.985 (true label: benign)
base value 0.77 + contributions 3.42 = log-odds 4.19
  compactness error        value    0.075  contribution +1.63 (toward benign)
  fractal dimension error  value    0.010  contribution +1.01 (toward benign)
  worst fractal dimension  value    0.103  contribution -0.78 (toward malignant)
In plain words: the model says benign mainly because of the compactness error and the fractal dimension error, while the worst fractal dimension pointed the other way.
"""
import numpy as np
import shap
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 0
EXAMPLE = 3          # which test case to explain
TOP = 3

data = load_breast_cancer()
X_tr, X_te, y_tr, y_te = train_test_split(data.data, data.target, test_size=0.3, random_state=SEED, stratify=data.target)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(X_tr, y_tr)
scaler, clf = model[0], model[1]

explainer = shap.LinearExplainer(clf, scaler.transform(X_tr))
x = scaler.transform(X_te[EXAMPLE:EXAMPLE + 1])
values = explainer.shap_values(x)[0]
logit = clf.decision_function(x)[0]
assert np.isclose(explainer.expected_value + values.sum(), logit)

p_benign = clf.predict_proba(x)[0, 1]
print(f"case {EXAMPLE}: predicted benign with probability {p_benign:.3f} (true label: {data.target_names[y_te[EXAMPLE]]})")
print(f"base value {explainer.expected_value:.2f} + contributions {values.sum():.2f} = log-odds {logit:.2f}")
order = np.argsort(-np.abs(values))[:TOP]
for i in order:
    direction = "benign" if values[i] > 0 else "malignant"
    print(f"  {data.feature_names[i]:<24} value {X_te[EXAMPLE, i]:8.3f}  contribution {values[i]:+.2f} (toward {direction})")
leaning = "benign" if p_benign > 0.5 else "malignant"
sign = 1 if leaning == "benign" else -1
pro = [data.feature_names[i] for i in order if sign * values[i] > 0]
con = [data.feature_names[i] for i in order if sign * values[i] < 0]
sentence = f"In plain words: the model says {leaning} mainly because of the {' and the '.join(pro)}"
sentence += f", while the {' and the '.join(con)} pointed the other way." if con else "."
print(sentence)
