"""A small hybrid-retrieval RAG over study notes, with an eval set

Approach:
Pieces:
- Chunking: each note is split into short chunks (about 60 words) that keep the note's title, so a citation points to a readable source.
- Hybrid retrieval: BM25 (`rank_bm25`) for exact terms, plus a TF-IDF vector search standing in for an embedding model (swap in your Week 4 MiniLM embeddings when you have them), merged with reciprocal rank fusion: each chunk scores Σ 1 / (60 + rank) over the two lists. Fusion needs no score calibration between the two systems.
- Prompt: the top 5 chunks, each tagged [1] to [5], with rules to answer only from them, cite the tag after every claim, and reply "I don't know" when the chunks don't contain the answer. `ask_llm` is where you call your LLM API or local model; it is left for you to fill in, and the script prints one finished prompt instead.
- Eval set: 20 questions, each with the note that answers it. Retrieval recall@5 is the share of questions whose answering note appears among the top 5 chunks. Faithfulness (every claim supported by a cited chunk) and correctness are scored by hand once `ask_llm` returns answers: mark each answer 0 or 1 for each.
Point `NOTES_DIR` at a folder of your own `.md` notes to use them; with no folder the script uses 12 built-in notes from this plan so it runs anywhere (then write your own 20 questions). On the small built-in set all three methods reach 1.00 recall@5, because the notes are short and use distinct words. On your own notes, where topics overlap and questions use different words from the notes, each single method usually misses some questions the other one finds, which is why hybrid retrieval is the usual default. Compare the three lines on your notes.
Common failure types to look for: the answer spans two chunks and only one is retrieved; the question uses a synonym that BM25 misses (fixed by the dense side); and the model answers from its own knowledge instead of saying "I don't know" when retrieval misses (fixed with a stricter prompt and an eval question whose answer isn't in the notes).

Expected output:
recall@5 bm25                     1.00
recall@5 tf-idf (dense stand-in)  1.00
recall@5 hybrid (RRF)             1.00

example prompt:
Answer the question using only the numbered notes below. Put the note number in brackets after each claim, like [2]. If the notes don't contain the answer, reply exactly: I don't know.

Notes:
[1] attention: Scaled dot-product attention computes softmax(QK^T / sqrt(d_k)) V. Dividing by the square root of the key dimension keeps the softmax from saturating. Multi-head attention runs several attention heads in parallel on projected inputs.
[2] onnx-export: Export a PyTorch model to ONNX with dynamic axes on the batch dimension. Check parity by comparing raw outputs with allclose and post-process ...
"""
import glob
import os
import re

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

NOTES_DIR = ""             # folder of your .md notes; empty uses the built-in notes
CHUNK_WORDS = 60
TOP_K = 5
RRF_K = 60

BUILTIN_NOTES = {
    "bias-variance": "Bias is error from a model too simple to capture the pattern; variance is error from fitting noise in the training data. A degree-15 polynomial on 40 points has low training error and high test error: overfitting. Regularisation, more data and simpler models reduce variance.",
    "cross-validation": "K-fold cross-validation splits the data into k folds and trains k times, each time testing on a different fold. Stratified folds keep class proportions. Report mean and standard deviation. Never tune on the test set.",
    "precision-recall": "Precision is the share of predicted positives that are correct; recall is the share of real positives that are found. With rare positives, use the precision-recall curve and average precision instead of accuracy or ROC AUC.",
    "calibration": "A calibrated model's predicted probabilities match observed frequencies. Check with a reliability diagram and the Brier score. Fix with Platt scaling (sigmoid) or isotonic regression on a held-out set.",
    "attention": "Scaled dot-product attention computes softmax(QK^T / sqrt(d_k)) V. Dividing by the square root of the key dimension keeps the softmax from saturating. Multi-head attention runs several attention heads in parallel on projected inputs.",
    "onnx-export": "Export a PyTorch model to ONNX with dynamic axes on the batch dimension. Check parity by comparing raw outputs with allclose and post-processed detections. Pre-processing must match exactly: colour order, resize method and normalisation.",
    "quantization": "INT8 post-training quantization needs a calibration set that covers real conditions such as night images. Expect about four times smaller weights. Quantization-aware training inserts fake-quant ops during fine-tuning when post-training quantization loses too much accuracy.",
    "drift": "Population stability index compares binned distributions; above about 0.2 is significant drift. The Kolmogorov-Smirnov test compares continuous distributions. Alert on sustained drift, route uncertain cases to human review and retrain.",
    "feature-store": "A feature store keeps one feature definition for training and serving, with an offline store for training data and an online store for low-latency lookups. Point-in-time joins prevent leakage from future feature values.",
    "ab-testing": "Choose the sample size with a power analysis before starting. Peeking at results daily and stopping early inflates the false-positive rate. Watch for sample ratio mismatch, a sign of a bug in assignment.",
    "vector-search": "HNSW builds a graph and trades recall for speed with efSearch. IVF clusters vectors and searches nprobe clusters. Measure recall at k against exact search and pick the cheapest index that meets the target.",
    "ctr-calibration": "When negatives are downsampled at rate w for training, predicted click-through rates are too high. Recalibrate with p / (p + (1 - p) / w) so auction bids use correct probabilities.",
}

EVAL = [
    ("What kind of error does a model that is too simple have?", "bias-variance"),
    ("Why does a high-degree polynomial do badly on test data?", "bias-variance"),
    ("How do stratified folds help in cross-validation?", "cross-validation"),
    ("Should I tune hyperparameters on the test set?", "cross-validation"),
    ("Which metric suits a dataset with very rare positives?", "precision-recall"),
    ("What does recall measure?", "precision-recall"),
    ("How can I check whether predicted probabilities are trustworthy?", "calibration"),
    ("What is isotonic regression used for?", "calibration"),
    ("Why divide by sqrt(d_k) in attention?", "attention"),
    ("What does multi-head attention do?", "attention"),
    ("How do I verify my ONNX model matches PyTorch?", "onnx-export"),
    ("Which pre-processing details must match between runtimes?", "onnx-export"),
    ("What should the INT8 calibration images contain?", "quantization"),
    ("When is quantization-aware training needed?", "quantization"),
    ("What PSI value indicates significant drift?", "drift"),
    ("Which test compares two continuous distributions?", "drift"),
    ("How do point-in-time joins prevent leakage?", "feature-store"),
    ("Why does stopping an A/B test early cause problems?", "ab-testing"),
    ("What does efSearch control?", "vector-search"),
    ("How do I fix click-through predictions after negative downsampling?", "ctr-calibration"),
]


def load_notes():
    if NOTES_DIR and os.path.isdir(NOTES_DIR):
        return {os.path.basename(p)[:-3]: open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(NOTES_DIR, "*.md"))}
    return BUILTIN_NOTES


def chunk(notes):
    chunks = []
    for title, text in notes.items():
        words = text.split()
        for i in range(0, len(words), CHUNK_WORDS):
            chunks.append({"source": title, "text": f"{title}: " + " ".join(words[i:i + CHUNK_WORDS])})
    return chunks


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


chunks = chunk(load_notes())
texts = [c["text"] for c in chunks]
bm25 = BM25Okapi([tokenize(t) for t in texts])
tfidf = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2)).fit(texts)
chunk_vecs = tfidf.transform(texts)


def rank_bm25(q):
    return list(np.argsort(-bm25.get_scores(tokenize(q))))


def rank_dense(q):
    return list(np.argsort(-(chunk_vecs @ tfidf.transform([q]).T).toarray().ravel()))


def rank_hybrid(q):
    scores = {}
    for ranking in (rank_bm25(q), rank_dense(q)):
        for r, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0) + 1 / (RRF_K + r + 1)
    return sorted(scores, key=scores.get, reverse=True)


def build_prompt(question, top):
    context = "\n".join(f"[{i + 1}] {chunks[j]['text']}" for i, j in enumerate(top))
    return ("Answer the question using only the numbered notes below. Put the note number in brackets after each "
            "claim, like [2]. If the notes don't contain the answer, reply exactly: I don't know.\n\n"
            f"Notes:\n{context}\n\nQuestion: {question}\nAnswer:")


def ask_llm(prompt):
    raise NotImplementedError("call your LLM API or local model here and return its text")


for name, ranker in (("bm25", rank_bm25), ("tf-idf (dense stand-in)", rank_dense), ("hybrid (RRF)", rank_hybrid)):
    hits = sum(any(chunks[j]["source"] == src for j in ranker(q)[:TOP_K]) for q, src in EVAL)
    print(f"recall@{TOP_K} {name:<24} {hits / len(EVAL):.2f}")

question = EVAL[8][0]
print("\nexample prompt:\n" + build_prompt(question, rank_hybrid(question)[:TOP_K])[:600] + " ...")
