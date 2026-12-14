"""IoU and average precision for one image and class

Approach:
IoU = intersection area / union area, with the intersection width and height clamped at 0 so disjoint boxes give 0. The vectorised version uses broadcasting: `a[:, None, :]` against `b[None, :, :]` gives an N×M matrix in one go.
For AP: sort detections by score, walk down the list and match each to the unmatched ground truth with the highest IoU ≥ the threshold (true positive), otherwise it's a false positive. A ground truth can be matched only once, so a duplicate detection is a false positive. Precision and recall after each detection give the PR curve. Make precision monotonically non-increasing from the right (the "envelope"), then sum precision × recall step, which is the all-point interpolation COCO and Ultralytics use. Ultralytics adds 101-point sampling, so expect small differences.

Expected output:
identical   IoU 1.000
no overlap  IoU 0.000
contained   IoU 0.250
half shift  IoU 0.333
vectorised matrix shape (4, 4) diagonal matches
AP@0.5 = 0.7556
perfect detections AP = 1.0000
"""
import numpy as np

IOU_THR = 0.5


def iou(a, b):
    """IoU of two [x1, y1, x2, y2] boxes."""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def iou_matrix(a, b):
    """N x M IoU for arrays of boxes, shapes (N, 4) and (M, 4)."""
    a, b = np.asarray(a, float)[:, None, :], np.asarray(b, float)[None, :, :]
    w = np.clip(np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0]), 0, None)
    h = np.clip(np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1]), 0, None)
    inter = w * h
    area_a = (a[..., 2] - a[..., 0]) * (a[..., 3] - a[..., 1])
    area_b = (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])
    return inter / (area_a + area_b - inter)


def average_precision(detections, ground_truths, iou_thr=IOU_THR):
    """detections: list of (box, score); ground_truths: list of boxes. One image, one class."""
    if not ground_truths:
        return 0.0
    dets = sorted(detections, key=lambda d: -d[1])
    matched = [False] * len(ground_truths)
    tp = []
    for box, _ in dets:
        ious = [iou(box, g) if not matched[j] else -1 for j, g in enumerate(ground_truths)]
        j = int(np.argmax(ious)) if ious else -1
        if j >= 0 and ious[j] >= iou_thr:
            matched[j] = True
            tp.append(1)
        else:
            tp.append(0)
    tp = np.array(tp)
    cum_tp = np.cumsum(tp)
    precision = cum_tp / np.arange(1, len(tp) + 1)
    recall = cum_tp / len(ground_truths)
    # precision envelope, then integrate over recall steps
    p = np.concatenate([[0], precision, [0]])
    r = np.concatenate([[0], recall, [recall[-1] if len(recall) else 0]])
    for i in range(len(p) - 2, -1, -1):
        p[i] = max(p[i], p[i + 1])
    steps = np.where(r[1:] != r[:-1])[0]
    return float(np.sum((r[steps + 1] - r[steps]) * p[steps + 1]))


cases = {
    "identical": ([0, 0, 10, 10], [0, 0, 10, 10], 1.0),
    "no overlap": ([0, 0, 10, 10], [20, 20, 30, 30], 0.0),
    "contained": ([0, 0, 10, 10], [2, 2, 7, 7], 25 / 100),
    "half shift": ([0, 0, 10, 10], [5, 0, 15, 10], 50 / 150),
}
for name, (a, b, want) in cases.items():
    got = iou(a, b)
    assert abs(got - want) < 1e-9, (name, got)
    print(f"{name:<11} IoU {got:.3f}")

boxes_a = np.array([c[0] for c in cases.values()])
boxes_b = np.array([c[1] for c in cases.values()])
m = iou_matrix(boxes_a, boxes_b)
assert np.allclose(np.diag(m), [c[2] for c in cases.values()])
print("vectorised matrix shape", m.shape, "diagonal matches")

gts = [[10, 10, 50, 50], [60, 60, 100, 100], [120, 20, 160, 60]]
dets = [([12, 12, 50, 52], 0.95),   # TP for gt 0
        ([11, 10, 49, 50], 0.90),   # duplicate of gt 0 -> FP
        ([62, 58, 101, 99], 0.80),  # TP for gt 1
        ([200, 200, 240, 240], 0.60),  # FP, nothing there
        ([125, 25, 165, 65], 0.40)]   # TP for gt 2 (IoU ~0.62)
print(f"AP@0.5 = {average_precision(dets, gts):.4f}")
print(f"perfect detections AP = {average_precision([(g, 1.0) for g in gts], gts):.4f}")
