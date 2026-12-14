"""Pruning (unstructured and structured) and knowledge distillation

Approach:
A 29k-parameter CNN on 8×8 digit images stands in for the ResNet-18 so it runs in seconds on a CPU; the steps are the same for a bigger model.
1. Unstructured pruning: `prune.l1_unstructured(module, "weight", 0.5)` zeroes the 50% smallest weights in every conv and linear layer. Accuracy barely moves and recovers after 2 epochs of fine-tuning, and half the weights are now zero. But latency doesn't improve, because the tensors are still dense and ordinary kernels multiply the zeros anyway. You only get speed from sparsity with sparse kernels or hardware that supports it (for example 2:4 sparsity on recent NVIDIA GPUs).
2. Structured pruning: remove whole channels. The script keeps the half of the channels in each conv with the largest L1 norm and builds a genuinely smaller network (`shrink`). Parameters fall from 29,066 to 9,930, accuracy drops sharply at first (to 0.785), and 2 epochs of fine-tuning bring it back to 0.972. This one is faster with standard kernels; turn on `SHOW_TIMES` to see roughly a 2× speed-up here. (`prune.ln_structured` only zeroes channels; to get the speed you have to remove them physically, as `shrink` does.)
3. Distillation: a 2.4k-parameter MLP student learns from the CNN teacher's temperature-softened outputs (T = 4) plus the true labels (loss = 0.7 × T² × KL + 0.3 × cross-entropy), compared with the same student trained on labels only. With only 200 labelled images, distillation helps (0.920 to 0.937), because the soft targets carry extra information about which digits look alike. With the full training set this easy task gives the labels-only student enough signal and distillation didn't help in my runs (0.959 vs 0.941). That is a useful interview point: distillation pays off most when labels are scarce or the teacher is much stronger than the student.

Expected output:
teacher: accuracy 0.978, 29,066 params
unstructured 50%: accuracy 0.972, after fine-tune 0.976, non-zero 14,586 of 29,066
structured 50% of channels: accuracy 0.785, after fine-tune 0.972, 9,930 params
student (2,410 params, 200 labels): labels only 0.920, distilled 0.937
"""
import copy
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.nn.utils.prune as prune
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

SEED = 0
PRUNE_AMOUNT = 0.5
FINETUNE_EPOCHS = 2
TEACHER_EPOCHS = 15
DISTIL_LABELS = 200
DISTIL_EPOCHS = 300
TEMPERATURE = 4.0
ALPHA = 0.7
SHOW_TIMES = False

torch.manual_seed(SEED)
torch.set_num_threads(1)
X, y = load_digits(return_X_y=True)
X = (X / 16).astype(np.float32).reshape(-1, 1, 8, 8)
X_train, X_test, y_train, y_test = map(torch.from_numpy, train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y))


def cnn(c1=32, c2=64):
    return nn.Sequential(nn.Conv2d(1, c1, 3, padding=1), nn.ReLU(), nn.Conv2d(c1, c2, 3, padding=1), nn.ReLU(),
                         nn.MaxPool2d(2), nn.Flatten(), nn.Linear(c2 * 16, 10))


def student():
    return nn.Sequential(nn.Flatten(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))


def train(model, X, y, epochs, loss_fn=None):
    gen = torch.Generator().manual_seed(SEED)
    opt = torch.optim.Adam(model.parameters(), 1e-3)
    for _ in range(epochs):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for i in range(0, len(X), 64):
            idx = perm[i:i + 64]
            opt.zero_grad()
            out = model(X[idx])
            loss = F.cross_entropy(out, y[idx]) if loss_fn is None else loss_fn(out, idx)
            loss.backward()
            opt.step()
    return model.eval()


def accuracy(model):
    with torch.no_grad():
        return (model(X_test).argmax(1) == y_test).float().mean().item()


def n_params(model):
    return sum(p.numel() for p in model.parameters())


def n_nonzero(model):
    return sum(int((p != 0).sum()) for p in model.parameters())


def latency_ms(model, repeats=200):
    with torch.no_grad():
        for _ in range(10):
            model(X_test[:64])
        t = time.perf_counter()
        for _ in range(repeats):
            model(X_test[:64])
    return (time.perf_counter() - t) / repeats * 1000


def shrink(model, keep=0.5):
    """Physically remove the lowest-L1 channels of both convs and slice the next layers to match."""
    c1, c2, fc = model[0], model[2], model[6]
    k1 = c1.weight.abs().sum((1, 2, 3)).argsort(descending=True)[:int(c1.out_channels * keep)].sort().values
    k2 = c2.weight.abs().sum((1, 2, 3)).argsort(descending=True)[:int(c2.out_channels * keep)].sort().values
    small = cnn(len(k1), len(k2))
    with torch.no_grad():
        small[0].weight.copy_(c1.weight[k1]); small[0].bias.copy_(c1.bias[k1])
        small[2].weight.copy_(c2.weight[k2][:, k1]); small[2].bias.copy_(c2.bias[k2])
        small[6].weight.copy_(fc.weight.view(10, c2.out_channels, 16)[:, k2].reshape(10, -1)); small[6].bias.copy_(fc.bias)
    return small.eval()


teacher = train(cnn(), X_train, y_train, TEACHER_EPOCHS)
print(f"teacher: accuracy {accuracy(teacher):.3f}, {n_params(teacher):,} params")

unstructured = copy.deepcopy(teacher)
layers = [m for m in unstructured.modules() if isinstance(m, (nn.Conv2d, nn.Linear))]
for m in layers:
    prune.l1_unstructured(m, "weight", PRUNE_AMOUNT)
print(f"unstructured {PRUNE_AMOUNT:.0%}: accuracy {accuracy(unstructured):.3f}", end="")
train(unstructured, X_train, y_train, FINETUNE_EPOCHS)
for m in layers:
    prune.remove(m, "weight")   # make the zeros permanent
print(f", after fine-tune {accuracy(unstructured):.3f}, non-zero {n_nonzero(unstructured):,} of {n_params(unstructured):,}")

structured = shrink(teacher, 1 - PRUNE_AMOUNT)
print(f"structured {PRUNE_AMOUNT:.0%} of channels: accuracy {accuracy(structured):.3f}", end="")
train(structured, X_train, y_train, FINETUNE_EPOCHS)
print(f", after fine-tune {accuracy(structured):.3f}, {n_params(structured):,} params")

if SHOW_TIMES:
    for name, m in (("teacher", teacher), ("unstructured", unstructured), ("structured", structured)):
        print(f"  {name}: {latency_ms(m):.2f} ms per batch of 64")

X_few, y_few = X_train[:DISTIL_LABELS], y_train[:DISTIL_LABELS]
with torch.no_grad():
    teacher_logits = teacher(X_few)


def distil_loss(out, idx):
    soft = F.kl_div(F.log_softmax(out / TEMPERATURE, 1), F.softmax(teacher_logits[idx] / TEMPERATURE, 1), reduction="batchmean")
    return ALPHA * soft * TEMPERATURE ** 2 + (1 - ALPHA) * F.cross_entropy(out, y_few[idx])


torch.manual_seed(1)
labels_only = train(student(), X_few, y_few, DISTIL_EPOCHS)
torch.manual_seed(1)
distilled = train(student(), X_few, y_few, DISTIL_EPOCHS, distil_loss)
print(f"student ({n_params(distilled):,} params, {DISTIL_LABELS} labels): labels only {accuracy(labels_only):.3f}, distilled {accuracy(distilled):.3f}")
