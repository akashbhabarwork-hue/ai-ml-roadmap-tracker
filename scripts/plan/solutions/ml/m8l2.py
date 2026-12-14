"""INT8 static quantization and what the calibration set does

Approach:
The script uses ONNX Runtime static quantization (weights INT8, activations UINT8, QDQ format) on a small CNN trained on 8×8 digit images, and stands in "night" images by scaling pixels down to a quarter of their brightness. It quantizes twice: once calibrated on a mix of day and night images, once on day images only, then compares size, accuracy and how far the INT8 logits are from FP32 (`relerr`, mean absolute difference divided by the mean absolute FP32 logit).
What the run shows:
- Size drops about 3.8× (607 KB to 158 KB), close to the 4× you expect from 32-bit to 8-bit weights.
- On day images INT8 matches FP32 accuracy exactly and agrees with FP32 on every prediction.
- Night images carry about twice the quantization error of day images with either calibration (relative error about 0.02 vs 0.01), because their activations are small and use only a few of the 256 levels. This is the "quantization hurts the hard cases first" effect from the lesson.
- Day-only calibration gives slightly more error on night images than mixed calibration (0.020 vs 0.019), and night accuracy differs by about one image either way. On this tiny model the calibration effect is too small to matter; on a real detector with many more layers and small, dim plates it is usually much larger, which is why the calibration set should be stratified across conditions. Measure it per slice rather than assuming.
For your plate model the same steps are `model.export(format="tflite", int8=True, data="calib.yaml")` with `calib.yaml` pointing at 200 to 300 stratified images, then `model.val()` per slice (all, small plates, night). FP16 is `half=True`; it usually halves size and costs almost nothing in mAP. Latency is behind `SHOW_TIMES`: INT8 speed-ups depend on the CPU having INT8 kernels, so measure on the phone too.

Expected output:
fp32: 606 KB
  day   accuracy 0.978 | agrees with fp32 1.000 | relerr 0.000
  night accuracy 0.978 | agrees with fp32 1.000 | relerr 0.000
int8, mixed calibration: 158 KB
  day   accuracy 0.978 | agrees with fp32 1.000 | relerr 0.010
  night accuracy 0.974 | agrees with fp32 0.996 | relerr 0.019
int8, day-only calibration: 158 KB
  day   accuracy 0.978 | agrees with fp32 1.000 | relerr 0.009
  night accuracy 0.976 | agrees with fp32 0.998 | relerr 0.020
"""
import logging
import os
import tempfile
import time
import warnings

import numpy as np
import onnxruntime as ort
import torch
import torch.nn as nn
from onnxruntime.quantization import CalibrationDataReader, QuantFormat, QuantType, quantize_static
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

SEED = 0
NIGHT_BRIGHTNESS = 0.25
CALIB_SIZE = 256
EPOCHS = 15
SHOW_TIMES = False

logging.getLogger().setLevel(logging.ERROR)
torch.manual_seed(SEED)
torch.set_num_threads(1)
rng = np.random.default_rng(SEED)


def night(images):
    return (images * NIGHT_BRIGHTNESS).astype(np.float32)


X, y = load_digits(return_X_y=True)
X = (X / 16).astype(np.float32).reshape(-1, 1, 8, 8)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)

# Train on day and night images so FP32 handles both.
model = nn.Sequential(nn.Conv2d(1, 32, 3, padding=1), nn.ReLU(), nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(),
                      nn.MaxPool2d(2), nn.Flatten(), nn.Linear(64 * 16, 128), nn.ReLU(), nn.Linear(128, 10))
Xt = torch.from_numpy(np.concatenate([X_train, night(X_train)]))
yt = torch.from_numpy(np.concatenate([y_train, y_train]))
opt = torch.optim.Adam(model.parameters(), 1e-3)
for _ in range(EPOCHS):
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), 64):
        idx = perm[i:i + 64]
        opt.zero_grad()
        nn.functional.cross_entropy(model(Xt[idx]), yt[idx]).backward()
        opt.step()
model.eval()

workdir = tempfile.mkdtemp()
fp32_path = os.path.join(workdir, "fp32.onnx")
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    torch.onnx.export(model, (torch.from_numpy(X_test[:1]),), fp32_path, input_names=["x"], output_names=["logits"],
                      dynamic_axes={"x": {0: "batch"}, "logits": {0: "batch"}}, dynamo=False)


class Reader(CalibrationDataReader):
    def __init__(self, images):
        self.items = iter([{"x": images[i:i + 1]} for i in range(len(images))])

    def get_next(self):
        return next(self.items, None)


def quantize(name, calib_images):
    path = os.path.join(workdir, name)
    quantize_static(fp32_path, path, Reader(calib_images), quant_format=QuantFormat.QDQ,
                    activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8)
    return path


pick = rng.choice(len(X_train), CALIB_SIZE, replace=False)
half = CALIB_SIZE // 2
models = {
    "fp32": fp32_path,
    "int8, mixed calibration": quantize("int8_mixed.onnx", np.concatenate([X_train[pick[:half]], night(X_train[pick[half:]])])),
    "int8, day-only calibration": quantize("int8_day.onnx", X_train[pick]),
}

reference = ort.InferenceSession(fp32_path, providers=["CPUExecutionProvider"])
for name, path in models.items():
    sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    print(f"{name}: {os.path.getsize(path) / 1000:.0f} KB")
    for split, images in (("day", X_test), ("night", night(X_test))):
        out = sess.run(None, {"x": images})[0]
        ref = reference.run(None, {"x": images})[0]
        acc = (out.argmax(1) == y_test).mean()
        agree = (out.argmax(1) == ref.argmax(1)).mean()
        rel = np.abs(out - ref).mean() / np.abs(ref).mean()
        print(f"  {split:<5} accuracy {acc:.3f} | agrees with fp32 {agree:.3f} | relerr {rel:.3f}")
    if SHOW_TIMES:
        t = time.perf_counter()
        for _ in range(50):
            sess.run(None, {"x": X_test})
        print(f"  latency {(time.perf_counter() - t) / 50 * 1000:.2f} ms per batch of {len(X_test)}")
