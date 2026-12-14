"""Experiment tracking with MLflow and data versioning with DVC

Approach:
Start the UI with `mlflow ui` (it serves http://127.0.0.1:5000 and stores runs in `./mlruns`). The script trains the Week 1 pipeline three times with different settings and, for each run, logs the parameters, a metric per "epoch" (here per CV fold), the git commit and the fitted model as an artifact. In the UI, select the three runs and press Compare to see parameters next to metrics. Register the best one with `mlflow.register_model(f"runs:/{run_id}/model", "breast-cancer-clf")`; the registry gives it a version number you can promote or roll back.
DVC, in a git repo with a `data/` folder:
```
pip install dvc
dvc init
dvc remote add -d localremote /tmp/dvc-store
dvc add data/plates_small          # writes data/plates_small.dvc and gitignores the folder
git add data/plates_small.dvc data/.gitignore .dvc/config
git commit -m "Track plates_small with DVC"
dvc push                           # copies the data to the remote
rm -rf data/plates_small && dvc pull   # restores it from the remote
```
Git stores only the small `.dvc` pointer (a content hash), so checking out an old commit and running `dvc pull` gives you exactly the data that commit trained on. Log that hash in MLflow too and every run is tied to both its code and its data.
This file needs `pip install mlflow` and writes an `mlruns` folder, so it wasn't run while writing these solutions.
"""
# verify: skip (needs mlflow and writes ./mlruns)
import subprocess

import mlflow
import mlflow.sklearn
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

EXPERIMENT = "week1-breast-cancer"
SETTINGS = [{"C": 0.01}, {"C": 1.0}, {"C": 100.0}]
SEED = 0


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


X, y = load_breast_cancer(return_X_y=True)
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
mlflow.set_experiment(EXPERIMENT)
best = (0.0, None)
for params in SETTINGS:
    with mlflow.start_run() as run:
        mlflow.log_params(params)
        mlflow.set_tag("git_commit", git_commit())
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, **params))
        scores = cross_val_score(model, X, y, cv=cv)
        for step, s in enumerate(scores):
            mlflow.log_metric("fold_accuracy", s, step=step)
        mlflow.log_metric("cv_accuracy", scores.mean())
        mlflow.sklearn.log_model(model.fit(X, y), "model")
        print(f"{params}: {scores.mean():.4f} (run {run.info.run_id[:8]})")
        if scores.mean() > best[0]:
            best = (scores.mean(), run.info.run_id)

version = mlflow.register_model(f"runs:/{best[1]}/model", "breast-cancer-clf")
print(f"registered run {best[1][:8]} as version {version.version}")
