"""A small training pipeline with an evaluation gate

Approach:
Five tasks in plain Python, each a function that takes the previous task's output: validate data, build a dataset version, train, evaluate against the current production model, and register only if the gate passes. A small `step` decorator logs each task and caches its result on disk, keyed by a hash of the task's name and inputs, so re-running after a failure at evaluation skips the data and training steps that already succeeded. The same structure maps directly onto Prefect (`@task` with `cache_key_fn=task_input_hash`, and `@flow` for `pipeline`).
The second run makes the eval step fail on purpose by setting `MIN_IMPROVEMENT` higher than the new model can reach. The output shows that validate, version and train are taken from the cache, the gate fails, and register never runs, so production keeps the old model.
Which steps to cache: data validation and dataset versioning (deterministic and often slow), and training keyed on dataset version plus config (the most expensive step). Don't cache evaluation against production, because the production model can change between runs, and never cache register, which must run fresh and only after a pass. Every step is idempotent: the dataset version is a content hash, and registering the same model twice gives the same version.

Expected output:
run 1 (gate requires any improvement):
  validate_data: ran
  build_dataset_version: ran
  train: ran
    candidate AUC 0.9895, needs 0.9850
  evaluate: ran
  register: ran
  registered as version 2
run 2 (gate set too high on purpose):
  validate_data: cached
  build_dataset_version: cached
  train: cached
    candidate AUC 0.9895, needs 1.0395
  stopped: eval gate failed; register did not run, production stays at version 2
"""
import hashlib
import json
import os
import pickle
import shutil
import tempfile

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

CACHE_DIR = os.path.join(tempfile.gettempdir(), "pipeline_cache_demo")
REGISTRY = {"production": {"version": 1, "auc": 0.985}}
TRAIN_CONFIG = {"C": 1.0, "max_iter": 5000}
SEED = 0

shutil.rmtree(CACHE_DIR, ignore_errors=True)
os.makedirs(CACHE_DIR)


def step(cache=True):
    def wrap(fn):
        def run(*args):
            key = hashlib.sha256(fn.__name__.encode() + pickle.dumps(args)).hexdigest()[:12]
            path = os.path.join(CACHE_DIR, f"{fn.__name__}-{key}.pkl")
            if cache and os.path.exists(path):
                print(f"  {fn.__name__}: cached")
                with open(path, "rb") as f:
                    return pickle.load(f)
            out = fn(*args)
            print(f"  {fn.__name__}: ran")
            if cache:
                with open(path, "wb") as f:
                    pickle.dump(out, f)
            return out
        return run
    return wrap


@step()
def validate_data():
    X, y = load_breast_cancer(return_X_y=True)
    assert not np.isnan(X).any(), "missing values"
    assert set(np.unique(y)) == {0, 1}, "unexpected labels"
    assert len(X) > 500, "too few rows"
    return X, y


@step()
def build_dataset_version(data):
    X, y = data
    version = hashlib.sha256(X.tobytes() + y.tobytes()).hexdigest()[:10]
    split = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)
    return version, split


@step()
def train(dataset, config_json):
    _, (X_tr, _, y_tr, _) = dataset
    return LogisticRegression(**json.loads(config_json)).fit(X_tr, y_tr)


@step(cache=False)
def evaluate(model, dataset, min_improvement):
    _, (_, X_te, _, y_te) = dataset
    auc = roc_auc_score(y_te, model.predict_proba(X_te)[:, 1])
    needed = REGISTRY["production"]["auc"] + min_improvement
    print(f"    candidate AUC {auc:.4f}, needs {needed:.4f}")
    if auc < needed:
        raise RuntimeError("eval gate failed")
    return auc


@step(cache=False)
def register(auc, dataset_version):
    REGISTRY["production"] = {"version": REGISTRY["production"]["version"] + 1, "auc": auc, "data": dataset_version}
    return REGISTRY["production"]["version"]


def pipeline(min_improvement):
    data = validate_data()
    dataset = build_dataset_version(data)
    model = train(dataset, json.dumps(TRAIN_CONFIG, sort_keys=True))
    try:
        auc = evaluate(model, dataset, min_improvement)
    except RuntimeError as e:
        print(f"  stopped: {e}; register did not run, production stays at version {REGISTRY['production']['version']}")
        return
    print(f"  registered as version {register(auc, dataset[0])}")


print("run 1 (gate requires any improvement):")
pipeline(min_improvement=0.0)
print("run 2 (gate set too high on purpose):")
pipeline(min_improvement=0.05)
