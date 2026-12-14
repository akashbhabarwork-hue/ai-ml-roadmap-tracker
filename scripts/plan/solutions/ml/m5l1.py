"""Type hints with Protocol, TypedDict, Literal and mypy --strict

Approach:
- `Detection` is a `TypedDict`: the box format stays a plain dict (JSON-friendly), but mypy now knows the keys and their types, so a typo like `det["socre"]` is an error.
- `Predictor` is a `Protocol`: any object with a matching `predict` method satisfies it, with no inheritance needed. That lets you swap the ONNX model for a fake in tests.
- `Precision = Literal["fp32", "fp16", "int8"]` turns a misspelt mode like "fp61" into a type error instead of a runtime surprise.
- A generic helper `first_or_default[T]` shows a TypeVar keeping the element type.
The script runs `mypy --strict` on itself when mypy is installed. The kind of bug strict mode finds in real code: a function that returns `None` on an empty input while callers assume a list, or a score compared to a string threshold read from config.

Expected output:
kept: [('plate', 0.91)]
first score or 0: 0.91
mypy --strict: no errors
"""
from __future__ import annotations

import subprocess
import sys
from typing import Literal, Protocol, Sequence, TypedDict, TypeVar

RUN_MYPY = True
CONF_THRESHOLD = 0.5

Precision = Literal["fp32", "fp16", "int8"]
T = TypeVar("T")


class Detection(TypedDict):
    box: tuple[float, float, float, float]
    score: float
    label: str


class Predictor(Protocol):
    precision: Precision

    def predict(self, image: bytes) -> list[Detection]: ...


class FakePlateModel:
    def __init__(self, precision: Precision = "fp32") -> None:
        self.precision: Precision = precision

    def predict(self, image: bytes) -> list[Detection]:
        return [
            {"box": (10.0, 20.0, 110.0, 50.0), "score": 0.91, "label": "plate"},
            {"box": (200.0, 40.0, 260.0, 60.0), "score": 0.32, "label": "plate"},
        ]


def first_or_default(items: Sequence[T], default: T) -> T:
    return items[0] if items else default


def keep_confident(model: Predictor, image: bytes, threshold: float = CONF_THRESHOLD) -> list[Detection]:
    return [d for d in model.predict(image) if d["score"] >= threshold]


dets = keep_confident(FakePlateModel("fp16"), b"...")
print("kept:", [(d["label"], d["score"]) for d in dets])
print("first score or 0:", first_or_default([d["score"] for d in dets], 0.0))

if RUN_MYPY and __name__ == "__main__":
    try:
        import mypy  # noqa: F401
    except ImportError:
        print("mypy not installed; run `pip install mypy` then `mypy --strict` on this file")
    else:
        r = subprocess.run([sys.executable, "-m", "mypy", "--strict", "--no-error-summary", __file__],
                           capture_output=True, text=True)
        print("mypy --strict:", "no errors" if r.returncode == 0 else r.stdout.strip())
