"""Fine-tuning DistilBERT vs a TF-IDF baseline

Approach:
Fine-tuning: tokenize with the model's own tokenizer, put a classification head on `distilbert-base-uncased`, and train with `Trainer` for 2 epochs at lr 2e-5. On a 5k-example SST-2 subset expect roughly 0.88 to 0.90 accuracy after a few minutes on a Colab T4.
Baseline: TF-IDF on word 1-2 grams plus logistic regression trains in seconds on a CPU and usually lands about 5 to 8 points lower on SST-2 (short sentences, where word order and negation matter). On long movie reviews (IMDB) the gap is much smaller. That comparison, accuracy per minute of training and per millisecond of inference, is the point of the exercise: a strong cheap baseline tells you whether the transformer is worth it.
This file needs internet access to Hugging Face and ideally a GPU, so it wasn't run while writing these solutions; the numbers above are typical values, not measured here. Run it on Colab with `pip install transformers datasets evaluate accelerate`.
"""
# verify: skip (needs Hugging Face downloads and ideally a GPU)
import time

import numpy as np
from datasets import load_dataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments

MODEL_NAME = "distilbert-base-uncased"
TRAIN_SIZE = 5000
EPOCHS = 2
LR = 2e-5
BATCH_SIZE = 32
SEED = 42

ds = load_dataset("glue", "sst2")
train = ds["train"].shuffle(seed=SEED).select(range(TRAIN_SIZE))
test = ds["validation"]  # SST-2's test labels are hidden, so use validation as the test set

# baseline
t = time.perf_counter()
vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
clf = LogisticRegression(max_iter=2000, C=4).fit(vec.fit_transform(train["sentence"]), train["label"])
pred = clf.predict(vec.transform(test["sentence"]))
print(f"TF-IDF + LR: acc {accuracy_score(test['label'], pred):.3f} F1 {f1_score(test['label'], pred):.3f} "
      f"({time.perf_counter() - t:.1f}s)")

# fine-tune
tok = AutoTokenizer.from_pretrained(MODEL_NAME)
enc = lambda b: tok(b["sentence"], truncation=True, max_length=128)
train_t, test_t = train.map(enc, batched=True), test.map(enc, batched=True)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2)


def metrics(eval_pred):
    logits, labels = eval_pred
    p = np.argmax(logits, axis=-1)
    return {"accuracy": accuracy_score(labels, p), "f1": f1_score(labels, p)}


args = TrainingArguments(output_dir="distilbert-sst2", num_train_epochs=EPOCHS, learning_rate=LR,
                         per_device_train_batch_size=BATCH_SIZE, per_device_eval_batch_size=64,
                         eval_strategy="epoch", save_strategy="no", seed=SEED, report_to=[])
trainer = Trainer(model=model, args=args, train_dataset=train_t, eval_dataset=test_t,
                  processing_class=tok, compute_metrics=metrics)
t = time.perf_counter()
trainer.train()
print(f"DistilBERT: {trainer.evaluate()} ({time.perf_counter() - t:.0f}s)")
