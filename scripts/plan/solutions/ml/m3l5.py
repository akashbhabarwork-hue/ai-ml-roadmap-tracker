"""Character tokenizer and batches for Tiny Shakespeare

Approach:
A character-level tokenizer is two dicts: `stoi` (character → id) and `itos` (id → character), built from the sorted set of characters. `decode(encode(s)) == s` must hold. Split the encoded tensor 90/10 by position (not randomly: neighbouring text would leak). `get_batch` picks random start offsets and returns x = data[i : i+block] and y = data[i+1 : i+block+1], so every position in x has its next character as the target; that's why `y[:, :-1] == x[:, 1:]`.
The file is downloaded once to `DATA_FILE` from Karpathy's char-rnn repository (about 1.1 MB).

Expected output:
characters: 1,115,394, vocab size: 65
train tokens: 1,003,854, val tokens: 111,540
batch shapes: (32, 64) (32, 64) and y is x shifted by one
first example: ' both parts\nThan seek the end of one, th'
"""
import urllib.request
from pathlib import Path

import torch

DATA_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
DATA_FILE = Path.home() / ".cache" / "tinyshakespeare.txt"
SPLIT = 0.9
BLOCK_SIZE = 64
BATCH_SIZE = 32
SEED = 1337

if not DATA_FILE.exists():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(DATA_URL, DATA_FILE)
text = DATA_FILE.read_text(encoding="utf-8")

chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
itos = {i: c for c, i in stoi.items()}


def encode(s: str) -> list[int]:
    return [stoi[c] for c in s]


def decode(ids: list[int]) -> str:
    return "".join(itos[i] for i in ids)


data = torch.tensor(encode(text), dtype=torch.long)
n = int(SPLIT * len(data))
splits = {"train": data[:n], "val": data[n:]}
gen = torch.Generator().manual_seed(SEED)


def get_batch(split: str, block_size: int = BLOCK_SIZE, batch_size: int = BATCH_SIZE):
    d = splits[split]
    ix = torch.randint(len(d) - block_size - 1, (batch_size,), generator=gen)
    x = torch.stack([d[i:i + block_size] for i in ix])
    y = torch.stack([d[i + 1:i + block_size + 1] for i in ix])
    return x, y


print(f"characters: {len(text):,}, vocab size: {len(chars)}")
print(f"train tokens: {len(splits['train']):,}, val tokens: {len(splits['val']):,}")
assert decode(encode("Hello there!")) == "Hello there!"
x, y = get_batch("train")
assert x.shape == y.shape == (BATCH_SIZE, BLOCK_SIZE)
assert torch.equal(y[:, :-1], x[:, 1:])
print("batch shapes:", tuple(x.shape), tuple(y.shape), "and y is x shifted by one")
print("first example:", repr(decode(x[0, :40].tolist())))
