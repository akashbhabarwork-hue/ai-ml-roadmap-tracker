"""pytest: parametrize, fixtures, raises and tmp_path

Approach:
In a real project the functions live in `src/` and the tests in `tests/test_metrics.py`; here they share one file so it runs on its own (it calls `pytest.main` on itself). What each test shows:
- `@pytest.mark.parametrize` runs one test body over many cases, and the ids make failures readable (`test_iou[contained]`).
- Touching edges is the classic off-by-one case: boxes that share only an edge have zero-area overlap, so IoU must be exactly 0.
- A fixture (`sample_detections`) builds test data once per test, so tests don't share mutable state.
- `pytest.raises(ValueError, match=...)` checks both the error type and its message for a malformed box (x2 < x1).
- `tmp_path` gives each test its own temporary folder, so writing a JSON report never touches real files.
Run `pytest -q` in the project; here the file prints a one-line summary.

Expected output:
pytest: 8 passed | exit code 0
"""
import json

import numpy as np
import pytest


def iou(a, b):
    for box in (a, b):
        if len(box) != 4 or box[2] < box[0] or box[3] < box[1]:
            raise ValueError(f"malformed box {box}: need [x1, y1, x2, y2] with x2 >= x1 and y2 >= y1")
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def average_precision(detections, ground_truths, iou_thr=0.5):
    if not ground_truths:
        return 0.0
    matched, tp = set(), []
    for box, _ in sorted(detections, key=lambda d: -d[1]):
        best = max(((iou(box, g), j) for j, g in enumerate(ground_truths) if j not in matched), default=(0, -1))
        hit = best[0] >= iou_thr
        if hit:
            matched.add(best[1])
        tp.append(hit)
    cum = np.cumsum(tp)
    precision, recall = cum / np.arange(1, len(tp) + 1), cum / len(ground_truths)
    p = np.maximum.accumulate(np.concatenate([precision, [0]])[::-1])[::-1]
    r = np.concatenate([[0], recall])
    return float(np.sum((r[1:] - r[:-1]) * p[:-1]))


def write_report(path, metrics):
    path.write_text(json.dumps(metrics, indent=2))


@pytest.fixture
def sample_detections():
    gts = [[0, 0, 10, 10], [20, 20, 30, 30]]
    dets = [([0, 0, 10, 10], 0.9), ([21, 21, 30, 30], 0.8), ([50, 50, 60, 60], 0.3)]
    return dets, gts


@pytest.mark.parametrize("a, b, expected", [
    pytest.param([0, 0, 10, 10], [0, 0, 10, 10], 1.0, id="identical"),
    pytest.param([0, 0, 10, 10], [20, 20, 30, 30], 0.0, id="disjoint"),
    pytest.param([0, 0, 10, 10], [2, 2, 7, 7], 0.25, id="contained"),
    pytest.param([0, 0, 10, 10], [10, 0, 20, 10], 0.0, id="touching-edges"),
])
def test_iou(a, b, expected):
    assert iou(a, b) == pytest.approx(expected)


def test_iou_rejects_malformed_box():
    with pytest.raises(ValueError, match="malformed box"):
        iou([10, 0, 0, 10], [0, 0, 5, 5])


def test_ap_perfect_and_with_false_positive(sample_detections):
    dets, gts = sample_detections
    assert average_precision([(g, 1.0) for g in gts], gts) == pytest.approx(1.0)
    assert average_precision(dets, gts) == pytest.approx(1.0)  # FP ranked last doesn't lower AP


def test_ap_low_scoring_hit_after_false_positive(sample_detections):
    _, gts = sample_detections
    dets = [([0, 0, 10, 10], 0.9), ([50, 50, 60, 60], 0.8), ([20, 20, 30, 30], 0.7)]
    assert average_precision(dets, gts) == pytest.approx(0.5 * 1.0 + 0.5 * (2 / 3))


def test_report_roundtrip(tmp_path, sample_detections):
    dets, gts = sample_detections
    report = tmp_path / "report.json"
    write_report(report, {"ap50": average_precision(dets, gts), "n_gt": len(gts)})
    assert json.loads(report.read_text()) == {"ap50": 1.0, "n_gt": 2}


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
