"""Semantic search over study notes, checked with FAISS

Approach:
Embed every note once, L2-normalise the vectors so a dot product equals cosine similarity, then a search is one matrix-vector product and a top-k. Recall@3 = the share of test questions whose expected note appears in the top 3.
The exercise uses `sentence-transformers/all-MiniLM-L6-v2`. That model is a Hugging Face download, which wasn't reachable while these solutions were written, so the script runs offline by default with an LSA stand-in (TF-IDF reduced with truncated SVD) and switches to MiniLM when you set `USE_MINILM = True` (`pip install sentence-transformers`). MiniLM understands paraphrases ("stops a model memorising" matches "regularization") much better, so expect its recall@3 to be at least as high. The FAISS part is the same either way: `IndexFlatIP` does exact inner-product search, so its top-k must match the NumPy result exactly.

Expected output:
hit  'why does my model fit noise and do badly on new data' -> notes [0, 27, 1] (expected 0)
hit  'how to stop test information affecting training' -> notes [2, 21, 0] (expected 2)
hit  'which penalty makes some weights exactly zero' -> notes [3, 6, 17] (expected 3)
hit  'turning off random neurons while training' -> notes [4, 8, 5] (expected 4)
hit  'how are gradients computed for every weight' -> notes [7, 22, 5] (expected 7)
hit  'difference between precision and recall' -> notes [15, 11, 10] (expected 10)
hit  'overlap of two bounding boxes' -> notes [16, 14, 15] (expected 14)
hit  'removing duplicate detections' -> notes [16, 14, 9] (expected 16)
hit  'why divide attention scores by the square root' -> notes [18, 17, 20] (expected 18)
hit  'speed up text generation by storing keys and values' -> notes [25, 29, 26] (expected 25)
recall@3: 1.00 (LSA stand-in)
FAISS IndexFlatIP gives identical top-3: True
"""
import faiss
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

USE_MINILM = False
K = 3
SVD_DIMS = 24
SEED = 0

NOTES = [
    "Bias is error from a model that is too simple; variance is error from a model that fits noise in the training data.",
    "Cross-validation splits data into folds and averages scores; fit preprocessing inside each fold to avoid leakage.",
    "Data leakage happens when information from the test set influences training, such as scaling on all rows.",
    "L2 regularization (ridge) shrinks weights towards zero; L1 (lasso) sets some weights exactly to zero.",
    "Dropout randomly zeroes activations during training so the network cannot rely on single neurons.",
    "Early stopping halts training when validation loss stops improving to prevent overfitting.",
    "Gradient descent updates weights by moving against the gradient of the loss; the learning rate sets the step.",
    "Backpropagation applies the chain rule layer by layer to compute gradients of the loss for every weight.",
    "Random forests average many decorrelated decision trees trained on bootstrap samples, reducing variance.",
    "Gradient boosting adds trees one at a time, each fitting the residual errors of the ensemble so far.",
    "Precision is the share of predicted positives that are correct; recall is the share of real positives found.",
    "F1 is the harmonic mean of precision and recall, useful when classes are imbalanced.",
    "ROC-AUC measures ranking quality across thresholds; average precision is more informative for rare positives.",
    "Calibration means predicted probabilities match observed frequencies; the Brier score measures it.",
    "IoU divides the overlap area of two boxes by the area of their union.",
    "Mean average precision averages the area under the precision-recall curve over classes and IoU thresholds.",
    "Non-maximum suppression removes duplicate boxes that overlap a higher-scoring box above an IoU threshold.",
    "Attention computes a weighted average of values, with weights from the softmax of query-key dot products.",
    "Scaling attention scores by the square root of the key dimension keeps softmax from saturating.",
    "A causal mask stops each token from attending to future tokens in a decoder.",
    "Multi-head attention runs several attention heads in parallel on smaller slices and concatenates them.",
    "Positional encodings add order information because attention by itself ignores token positions.",
    "Pre-norm transformer blocks apply layer normalization before attention and the feed-forward network.",
    "Learning rate warmup increases the rate slowly at the start of training to avoid unstable early updates.",
    "Gradient clipping caps the gradient norm so a single bad batch cannot blow up the weights.",
    "A KV cache stores past keys and values so generation only processes the newest token each step.",
    "Quantization stores weights in fewer bits, such as INT8, to cut memory and speed up inference.",
    "Fine-tuning adapts a pretrained model to a new task with a small learning rate and few epochs.",
    "Vision transformers split an image into patches and treat each flattened patch as a token.",
    "Embeddings map text to vectors so that similar meanings end up close together.",
    "Cosine similarity compares the angle between vectors; on normalised vectors it equals the dot product.",
    "Retrieval-augmented generation retrieves relevant documents and puts them in the prompt before answering.",
]
QUESTIONS = [
    ("why does my model fit noise and do badly on new data", 0),
    ("how to stop test information affecting training", 2),
    ("which penalty makes some weights exactly zero", 3),
    ("turning off random neurons while training", 4),
    ("how are gradients computed for every weight", 7),
    ("difference between precision and recall", 10),
    ("overlap of two bounding boxes", 14),
    ("removing duplicate detections", 16),
    ("why divide attention scores by the square root", 18),
    ("speed up text generation by storing keys and values", 25),
]


def embed(texts, fit_on):
    if USE_MINILM:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        return model.encode(texts, normalize_embeddings=True)
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit(fit_on)
    svd = TruncatedSVD(SVD_DIMS, random_state=SEED).fit(vec.transform(fit_on))
    z = svd.transform(vec.transform(texts))
    return z / np.linalg.norm(z, axis=1, keepdims=True)


note_vecs = embed(NOTES, NOTES).astype("float32")
q_vecs = embed([q for q, _ in QUESTIONS], NOTES).astype("float32")


def search(query_vec, k=K):
    scores = note_vecs @ query_vec
    top = np.argsort(-scores, kind="stable")[:k]
    return top, scores[top]


hits = 0
for (question, expected), qv in zip(QUESTIONS, q_vecs):
    top, _ = search(qv)
    hit = expected in top
    hits += hit
    print(f"{'hit ' if hit else 'MISS'} {question!r} -> notes {top.tolist()} (expected {expected})")
print(f"recall@{K}: {hits / len(QUESTIONS):.2f} ({'MiniLM' if USE_MINILM else 'LSA stand-in'})")

index = faiss.IndexFlatIP(note_vecs.shape[1])
index.add(note_vecs)
_, faiss_top = index.search(q_vecs, K)
numpy_top = np.array([search(qv)[0] for qv in q_vecs])
print("FAISS IndexFlatIP gives identical top-3:", bool(np.array_equal(faiss_top, numpy_top)))
