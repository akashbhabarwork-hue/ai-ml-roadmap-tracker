"""CI with an evaluation gate

Approach:
`.github/workflows/ci.yml`:
```
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12", cache: pip}
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: ruff check .
      - run: mypy app
      - run: pytest -q
      - run: python eval_gate.py --min-map50 0.85
      - run: docker build -t plate-service:ci .
      - run: |
          docker run -d -p 8000:8000 --name svc plate-service:ci
          for i in $(seq 1 30); do curl -fs localhost:8000/health && exit 0; sleep 1; done
          docker logs svc; exit 1
```
The gate runs the model on a small validation subset committed to the repo (a few dozen images and labels) and exits non-zero if mAP50 is below the threshold, which fails the job and blocks the merge. Set the threshold a little below today's number (for example today's value minus 0.02) so normal noise passes but a real regression fails.
The script below is the gate's logic with a simulated model, so it runs anywhere. It shows the deliberate break from the exercise: feeding images normalised to 0..255 instead of 0..1 (a classic preprocessing bug) wrecks the predictions, mAP50 falls below the threshold and the gate returns exit code 1. In CI you'd call `sys.exit(gate(...))`.

Expected output:
correct preprocessing: mAP50 1.000 vs threshold 0.85 -> PASS (exit code 0)
broken normalisation: mAP50 0.000 vs threshold 0.85 -> FAIL (exit code 1)
"""
import sys

import numpy as np

MIN_MAP50 = 0.85
IOU_THR = 0.5
N_IMAGES = 40
SEED = 0


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def map50(preds, gts):
    scored, n_gt = [], sum(len(g) for g in gts)
    for dets, gt in zip(preds, gts):
        used = set()
        for *box, score in sorted(dets, key=lambda d: -d[4]):
            best = max(((iou(box, g), j) for j, g in enumerate(gt) if j not in used), default=(0, -1))
            if best[0] >= IOU_THR:
                used.add(best[1])
            scored.append((score, best[0] >= IOU_THR))
    scored.sort(key=lambda s: -s[0])
    tp = np.cumsum([h for _, h in scored])
    precision, recall = tp / np.arange(1, len(scored) + 1), tp / n_gt
    env = np.maximum.accumulate(precision[::-1])[::-1]
    return float(np.sum(np.diff(np.concatenate([[0], recall])) * env))


def make_validation_set(rng):
    images, gts = [], []
    for _ in range(N_IMAGES):
        x, y = rng.uniform(20, 500), rng.uniform(20, 300)
        gts.append([[x, y, x + 120, y + 35]])
        images.append(rng.uniform(0, 1, (8, 8)))  # stands in for pixels already scaled to 0..1
    return images, gts


def model(image, gt_hint, rng):
    """Simulated detector: accurate when inputs are in 0..1, lost when they're not."""
    scale_ok = image.max() <= 1.0
    x1, y1, x2, y2 = gt_hint
    if scale_ok:
        jitter = rng.normal(0, 4, 4)
        dets = [[x1 + jitter[0], y1 + jitter[1], x2 + jitter[2], y2 + jitter[3], rng.uniform(0.7, 0.99)]]
        if rng.random() < 0.1:
            dets.append([x1 + 200, y1, x2 + 200, y2, rng.uniform(0.3, 0.6)])  # occasional false positive
        return dets
    shift = rng.uniform(40, 120)
    return [[x1 + shift, y1 + shift, x2 + shift, y2 + shift, rng.uniform(0.5, 0.9)]]


def gate(normalise, label):
    rng = np.random.default_rng(SEED)
    images, gts = make_validation_set(rng)
    preds = [model(img if normalise else img * 255.0, gt[0], rng) for img, gt in zip(images, gts)]
    score = map50(preds, gts)
    passed = score >= MIN_MAP50
    print(f"{label}: mAP50 {score:.3f} vs threshold {MIN_MAP50} -> {'PASS' if passed else 'FAIL'} (exit code {0 if passed else 1})")
    return 0 if passed else 1


if __name__ == "__main__":
    codes = [gate(True, "correct preprocessing"), gate(False, "broken normalisation")]
    assert codes == [0, 1]
    sys.exit(0)
