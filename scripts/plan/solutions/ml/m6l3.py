"""Packaging platekit with a src layout and a CLI

Approach:
Layout:
```
platekit/
  pyproject.toml
  src/platekit/__init__.py
  src/platekit/metrics.py   # iou, nms, average_precision
  src/platekit/cli.py       # the code below
  tests/test_metrics.py
```
pyproject.toml:
```
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "platekit"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["numpy>=1.26"]

[project.optional-dependencies]
dev = ["pytest", "hypothesis", "ruff", "mypy"]

[project.scripts]
platekit = "platekit.cli:main"
```
The src layout means tests import the installed package, not the folder you happen to be in, so packaging mistakes (a missing file) show up in tests. Steps: `python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"`, then `platekit eval --pred preds.json --gt gt.json`. Build with `python -m build` (or `pip wheel . -w dist`), create a second fresh venv, `pip install dist/platekit-0.1.0-py3-none-any.whl` and run the CLI again from another folder to prove the wheel is self-contained.
The code below is `cli.py`. A CLI with flags was what the exercise asked for, so it uses `argparse`; run directly with no arguments, it writes two small JSON files to a temporary folder and evaluates them, so you can see the output format.

Expected output:
$ platekit eval --pred preds.json --gt gt.json
precision 0.667  recall 0.667  mAP50 0.667
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

IOU_THR = 0.5


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def evaluate(preds: dict, gts: dict, thr: float = IOU_THR) -> dict:
    """preds: {image: [[x1, y1, x2, y2, score], ...]}, gts: {image: [[x1, y1, x2, y2], ...]}."""
    scored, n_gt = [], sum(len(v) for v in gts.values())
    for image, dets in preds.items():
        gt, used = gts.get(image, []), set()
        for d in sorted(dets, key=lambda d: -d[4]):
            best = max(((iou(d[:4], g), j) for j, g in enumerate(gt) if j not in used), default=(0, -1))
            hit = best[0] >= thr
            if hit:
                used.add(best[1])
            scored.append((d[4], hit))
    scored.sort(key=lambda s: -s[0])
    tp = np.cumsum([h for _, h in scored])
    precision, recall = tp / np.arange(1, len(scored) + 1), tp / max(n_gt, 1)
    env = np.maximum.accumulate(precision[::-1])[::-1]
    ap = float(np.sum(np.diff(np.concatenate([[0], recall])) * env))
    return {"precision": float(precision[-1]), "recall": float(recall[-1]), "mAP50": ap}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="platekit")
    sub = parser.add_subparsers(dest="command", required=True)
    ev = sub.add_parser("eval", help="score predictions against ground truth")
    ev.add_argument("--pred", type=Path, required=True)
    ev.add_argument("--gt", type=Path, required=True)
    ev.add_argument("--iou", type=float, default=IOU_THR)
    args = parser.parse_args(argv)
    m = evaluate(json.loads(args.pred.read_text()), json.loads(args.gt.read_text()), args.iou)
    print(f"precision {m['precision']:.3f}  recall {m['recall']:.3f}  mAP50 {m['mAP50']:.3f}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(main())
    with tempfile.TemporaryDirectory() as tmp:
        gt = {"img1.jpg": [[0, 0, 10, 10], [20, 20, 30, 30]], "img2.jpg": [[5, 5, 15, 15]]}
        pred = {"img1.jpg": [[0, 0, 10, 10, 0.9], [40, 40, 50, 50, 0.6]],
                "img2.jpg": [[5, 6, 15, 15, 0.8]]}
        (Path(tmp) / "gt.json").write_text(json.dumps(gt))
        (Path(tmp) / "preds.json").write_text(json.dumps(pred))
        print("$ platekit eval --pred preds.json --gt gt.json")
        main(["eval", "--pred", str(Path(tmp) / "preds.json"), "--gt", str(Path(tmp) / "gt.json")])
