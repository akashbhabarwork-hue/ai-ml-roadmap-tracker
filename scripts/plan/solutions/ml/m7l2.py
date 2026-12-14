"""Export to ONNX with a dynamic batch axis and check parity

Approach:
Export with `dynamic_axes` on dimension 0 of the input and output, so one ONNX file serves batch 1 and batch 8. In Netron the input then shows as `images: float32[batch, 3, 64, 64]`. Parity has two levels:
1. Raw outputs: run the same inputs through PyTorch (in `eval()` mode, so dropout and batch-norm behave like inference) and ONNX Runtime, then `np.allclose` with a tolerance around 1e-4. Exact equality is not expected, because kernels sum in different orders.
2. After post-processing: run both outputs through the same post-processing and compare the final decisions. For a detector that means the same boxes after NMS and the same mAP50. Here the stand-in model is a small classifier, so the check is that the top class agrees on all 20 images.
The real plate model is a YOLO you'd export with Ultralytics (`model.export(format="onnx", dynamic=True)`); this file uses a small stand-in CNN so the parity code runs anywhere. Timing is behind `SHOW_TIMES` because it varies by machine; ONNX Runtime is usually as fast as or faster than eager PyTorch on CPU, and batching improves per-image throughput for both.

Expected output:
ONNX input: images ['batch', 3, 64, 64] | output: ['batch', 10]
raw outputs close (atol=0.0001): True
same top class on all images: True
batch 1 and batch 8 both run: (1, 10) (8, 10)
"""
import os
import tempfile
import time
import warnings

import numpy as np
import onnxruntime as ort
import torch
import torch.nn as nn

N_IMAGES = 20
IMAGE_SIZE = 64
N_CLASSES = 10
ATOL = 1e-4
SEED = 0
SHOW_TIMES = False
TIMING_REPEATS = 20

torch.manual_seed(SEED)
model = nn.Sequential(
    nn.Conv2d(3, 16, 3, padding=1), nn.BatchNorm2d(16), nn.ReLU(), nn.MaxPool2d(2),
    nn.Conv2d(16, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.AdaptiveAvgPool2d(1),
    nn.Flatten(), nn.Dropout(0.2), nn.Linear(32, N_CLASSES),
).eval()

path = os.path.join(tempfile.mkdtemp(), "plate_standin.onnx")
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    torch.onnx.export(model, (torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE),), path,
                      input_names=["images"], output_names=["logits"],
                      dynamic_axes={"images": {0: "batch"}, "logits": {0: "batch"}}, dynamo=False)
session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
inp = session.get_inputs()[0]
print("ONNX input:", inp.name, inp.shape, "| output:", session.get_outputs()[0].shape)

images = np.random.default_rng(SEED).normal(size=(N_IMAGES, 3, IMAGE_SIZE, IMAGE_SIZE)).astype(np.float32)
with torch.no_grad():
    torch_out = model(torch.from_numpy(images)).numpy()
onnx_out = session.run(None, {"images": images})[0]
print(f"raw outputs close (atol={ATOL}):", np.allclose(torch_out, onnx_out, atol=ATOL))
print("same top class on all images:", bool((torch_out.argmax(1) == onnx_out.argmax(1)).all()))
print("batch 1 and batch 8 both run:", session.run(None, {"images": images[:1]})[0].shape,
      session.run(None, {"images": images[:8]})[0].shape)

if SHOW_TIMES:
    for bs in (1, 8):
        x = images[:bs]
        with torch.no_grad():
            t = time.perf_counter()
            for _ in range(TIMING_REPEATS):
                model(torch.from_numpy(x))
            t_torch = (time.perf_counter() - t) / TIMING_REPEATS
        t = time.perf_counter()
        for _ in range(TIMING_REPEATS):
            session.run(None, {"images": x})
        t_onnx = (time.perf_counter() - t) / TIMING_REPEATS
        print(f"batch {bs}: torch {t_torch * 1000:.2f} ms, onnxruntime {t_onnx * 1000:.2f} ms")
