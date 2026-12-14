"""Box dataclass, a Detections container and pydantic validation

Approach:
`@dataclass(frozen=True, slots=True)` gives you `__init__`, `__repr__` and `__eq__` for free, makes instances immutable (safe to share and hash) and avoids a per-instance `__dict__`, which saves memory when you hold thousands of boxes. `order=False` plus a custom `__lt__` makes `sorted()` order boxes by score. The container implements the sequence protocol (`__len__`, `__iter__`, `__getitem__`), so `len()`, `for` and slicing just work.
pydantic validates data at the boundary (an API request), where you can't trust the input: `Field(gt=0)` rejects a negative width with a clear message naming the field, the rule and the bad value.

Expected output:
Box(x1=0, y1=0, x2=10, y2=10, score=0.9, label='plate')
area 100, IoU 0.333, a > b by score: True
frozen: FrozenInstanceError
Detections(3 boxes) -> Detections(2 boxes) | sorted scores: [0.4, 0.7, 0.9]
dets[0]: 0.4 | dets[1:]: Detections(2 boxes)
image_id='img_001' width=640 height=480 min_score=0.5
ValidationError on 'width': Input should be greater than 0 (got -640)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, overload

from pydantic import BaseModel, Field, ValidationError

MIN_SCORE = 0.5


@dataclass(frozen=True, slots=True)
class Box:
    x1: float
    y1: float
    x2: float
    y2: float
    score: float = 1.0
    label: str = "plate"

    @classmethod
    def from_xywh(cls, x: float, y: float, w: float, h: float, score: float = 1.0, label: str = "plate") -> Box:
        return cls(x, y, x + w, y + h, score, label)

    @property
    def area(self) -> float:
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)

    def iou(self, other: Box) -> float:
        w = max(0.0, min(self.x2, other.x2) - max(self.x1, other.x1))
        h = max(0.0, min(self.y2, other.y2) - max(self.y1, other.y1))
        inter = w * h
        union = self.area + other.area - inter
        return inter / union if union else 0.0

    def __lt__(self, other: Box) -> bool:
        return self.score < other.score


class Detections:
    def __init__(self, boxes: list[Box]) -> None:
        self._boxes = list(boxes)

    def __len__(self) -> int:
        return len(self._boxes)

    def __iter__(self) -> Iterator[Box]:
        return iter(self._boxes)

    @overload
    def __getitem__(self, i: int) -> Box: ...
    @overload
    def __getitem__(self, i: slice) -> Detections: ...

    def __getitem__(self, i: int | slice) -> Box | Detections:
        return Detections(self._boxes[i]) if isinstance(i, slice) else self._boxes[i]

    def filter(self, min_score: float) -> Detections:
        return Detections([b for b in self._boxes if b.score >= min_score])

    def __repr__(self) -> str:
        return f"Detections({len(self)} boxes)"


class InferenceRequest(BaseModel):
    image_id: str
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    min_score: float = Field(default=0.5, ge=0, le=1)


a = Box(0, 0, 10, 10, score=0.9)
b = Box.from_xywh(5, 0, 10, 10, score=0.4)
print(a)
print(f"area {a.area}, IoU {a.iou(b):.3f}, a > b by score: {a > b}")
try:
    a.score = 0.1  # type: ignore[misc]
except AttributeError as e:
    print("frozen:", type(e).__name__)
dets = Detections([b, a, Box(20, 20, 30, 30, score=0.7)])
print(dets, "->", dets.filter(MIN_SCORE), "| sorted scores:", [x.score for x in sorted(dets)])
print("dets[0]:", dets[0].score, "| dets[1:]:", dets[1:])

print(InferenceRequest(image_id="img_001", width=640, height=480))
try:
    InferenceRequest(image_id="img_002", width=-640, height=480)
except ValidationError as e:
    err = e.errors()[0]
    print(f"ValidationError on {err['loc'][0]!r}: {err['msg']} (got {err['input']})")
