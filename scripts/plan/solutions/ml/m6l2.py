"""Property tests, NMS invariants and a fake HTTP client

Approach:
- Hypothesis generates hundreds of random valid boxes and checks properties that must always hold: IoU(a, b) == IoU(b, a) and 0 ≤ IoU ≤ 1. The bug it typically finds is a degenerate box (zero width or height): two zero-area boxes give union 0 and a ZeroDivisionError. The fix, already in `iou`, is to return 0 when the union is 0.
- NMS invariants: output size ≤ input size, kept boxes are a subset of the input, and no two kept boxes overlap above the threshold. Testing properties is more robust than hard-coding one expected output.
- `run_inference(client, paths)` takes the HTTP client as an argument (dependency injection), so the test passes a `FakeClient` that returns canned JSON and records calls: no network, no server, fully deterministic. The test also checks that a failed call is reported, not silently dropped.
`database=None` stops Hypothesis writing a `.hypothesis` folder next to the file.

Expected output:
pytest: 3 passed | exit code 0
"""
import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

IOU_THR = 0.5


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0  # union 0 happens for two zero-area boxes


def nms(boxes, scores, thr=IOU_THR):
    order = list(np.argsort(scores)[::-1])
    keep = []
    while order:
        i = order.pop(0)
        keep.append(int(i))
        order = [j for j in order if iou(boxes[i], boxes[j]) <= thr]
    return keep


def run_inference(client, paths):
    results, errors = {}, {}
    for p in paths:
        resp = client.post("/detect", files={"image": p})
        if resp["status"] == 200:
            results[p] = resp["json"]["boxes"]
        else:
            errors[p] = resp["status"]
    return results, errors


coord = st.floats(min_value=0, max_value=1000, allow_nan=False)


@st.composite
def boxes(draw):
    x1, y1 = draw(coord), draw(coord)
    w, h = draw(st.floats(0, 500)), draw(st.floats(0, 500))
    return [x1, y1, x1 + w, y1 + h]


@settings(database=None, max_examples=300)
@given(boxes(), boxes())
def test_iou_symmetric_and_bounded(a, b):
    v = iou(a, b)
    assert v == pytest.approx(iou(b, a))
    assert 0.0 <= v <= 1.0 + 1e-9


@settings(database=None, max_examples=100)
@given(st.lists(st.tuples(boxes(), st.floats(0, 1)), min_size=0, max_size=30))
def test_nms_invariants(items):
    bxs, scores = [b for b, _ in items], [s for _, s in items]
    keep = nms(bxs, scores)
    assert len(keep) <= len(bxs)
    assert len(set(keep)) == len(keep)
    for i in keep:
        for j in keep:
            if i < j:
                assert iou(bxs[i], bxs[j]) <= IOU_THR


class FakeClient:
    def __init__(self, responses):
        self.responses, self.calls = responses, []

    def post(self, url, files):
        self.calls.append((url, files["image"]))
        return self.responses[files["image"]]


def test_run_inference_with_fake_client():
    client = FakeClient({
        "a.jpg": {"status": 200, "json": {"boxes": [[1, 2, 3, 4, 0.9]]}},
        "b.jpg": {"status": 503, "json": {}},
    })
    results, errors = run_inference(client, ["a.jpg", "b.jpg"])
    assert results == {"a.jpg": [[1, 2, 3, 4, 0.9]]}
    assert errors == {"b.jpg": 503}
    assert client.calls == [("/detect", "a.jpg"), ("/detect", "b.jpg")]


class _Counter:
    def __init__(self):
        self.counts = {}

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.outcome != "passed":
            self.counts[report.outcome] = self.counts.get(report.outcome, 0) + 1


if __name__ == "__main__":
    import pytest
    counter = _Counter()
    code = pytest.main([__file__, "-p", "no:cacheprovider", "-p", "no:terminal"], plugins=[counter])
    print("pytest:", ", ".join(f"{n} {k}" for k, n in sorted(counter.counts.items())), "| exit code", int(code))
