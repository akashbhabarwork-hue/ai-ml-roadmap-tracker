"""Attention as a soft dictionary lookup in NumPy

Approach:
Each token has a vector. The query is compared with every key by a dot product (a similarity score), softmax turns the scores into weights that are positive and sum to 1, and the output is the weighted average of the values. So attention is a dictionary lookup where, instead of picking one key exactly, you blend all of them by how well they match.
The vectors here are hand-made so you can read them: dimension 0 means "vehicle-ish", 1 means "number-ish", 2 means "function word". Querying with "plate" puts most weight on "plate" itself and on "number" and "car", which share its features; querying with "the" puts most weight on "the". The weights say how much each token's information flows into the query token's new representation.

Expected output:
query 'plate': the=0.01  car=0.19  plate=0.62  number=0.19
   output vector [0.7  0.7  0.01]
query 'the': the=0.87  car=0.04  plate=0.04  number=0.04
   output vector [0.08 0.08 0.87]
query 'number': the=0.03  car=0.05  plate=0.37  number=0.55
   output vector [0.4  0.85 0.03]
"""
import numpy as np

TOKENS = ["the", "car", "plate", "number"]
VECTORS = np.array([
    [0.0, 0.0, 1.0],  # the: function word
    [1.0, 0.1, 0.0],  # car: vehicle
    [0.8, 0.8, 0.0],  # plate: vehicle and number
    [0.1, 1.0, 0.0],  # number: number
])
SCALE = 3.0  # sharpens the softmax so the effect is easy to see


def softmax(x):
    e = np.exp(x - x.max())
    return e / e.sum()


def attend(query_word):
    q = VECTORS[TOKENS.index(query_word)]
    scores = VECTORS @ q * SCALE   # keys = the token vectors
    weights = softmax(scores)
    output = weights @ VECTORS     # values = the token vectors
    print(f"query {query_word!r}: " + "  ".join(f"{t}={w:.2f}" for t, w in zip(TOKENS, weights)))
    print(f"   output vector {np.round(output, 2)}")


for word in ("plate", "the", "number"):
    attend(word)
