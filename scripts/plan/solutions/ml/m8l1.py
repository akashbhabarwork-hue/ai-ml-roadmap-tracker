"""TFLite FP32 vs FP16 export and parity with the ONNX model

Approach:
Export both versions with Ultralytics (`model.export(format="tflite")` writes `*_float32.tflite` and `*_float16.tflite` into a `*_saved_model` folder), then run the same 20 validation images through ONNX Runtime and the LiteRT interpreter. The script below does that and reports, per model, the largest difference in raw outputs against ONNX and the mAP50 from `model.val()`.
What to expect: FP32 TFLite matches ONNX to around 1e-4 (same maths, different kernels). FP16 differs more (around 1e-2 on raw scores) but mAP50 usually moves by less than 0.5 points, because box decisions survive small score changes. If FP16 loses more than that, check that the export didn't also change the input size or the NMS settings.
Two traps worth checking first:
1. Layout. TFLite models from Ultralytics take NHWC input (`1, 640, 640, 3`), while ONNX takes NCHW. Transpose with `img.transpose(0, 2, 3, 1)`, or the comparison is meaningless.
2. Pre-processing. Use exactly the same letterbox resize and 0..1 scaling for both runtimes, or you're measuring pre-processing differences instead of the model.
On the phone, the LiteRT benchmark tool (`benchmark_model --graph=model.tflite --use_gpu=true --num_threads=4`) prints average latency and, with `--enable_op_profiling=true`, which ops ran on which delegate. Ops the GPU delegate can't run fall back to CPU. For YOLO exports the usual suspects are the final reshape, concat and the decoding ops at the end of the graph; each fallback adds a copy between GPU and CPU memory, which is why a model with a few CPU ops can be slower on GPU than expected.
This needs `ultralytics`, `ai-edge-litert` (or `tflite-runtime`) and your trained `plate.pt`, so it wasn't run while writing these solutions.
"""
# verify: skip (needs ultralytics, ai-edge-litert and the plate model)
import glob

import numpy as np
import onnxruntime as ort
from ai_edge_litert.interpreter import Interpreter  # or: from tflite_runtime.interpreter import Interpreter
from PIL import Image
from ultralytics import YOLO

WEIGHTS = "plate.pt"
DATA_YAML = "plates.yaml"
VAL_IMAGES = sorted(glob.glob("datasets/plates/images/val/*.jpg"))[:20]
IMGSZ = 640

model = YOLO(WEIGHTS)
onnx_path = model.export(format="onnx", imgsz=IMGSZ)
saved = model.export(format="tflite", imgsz=IMGSZ)          # writes float32 and float16 files
tflite_paths = {"fp32": saved.replace("float16", "float32") if "float16" in saved else saved,
                "fp16": saved.replace("float32", "float16") if "float32" in saved else saved}


def letterbox(path, size=IMGSZ):
    img = Image.open(path).convert("RGB")
    scale = size / max(img.size)
    img = img.resize((round(img.width * scale), round(img.height * scale)))
    canvas = Image.new("RGB", (size, size), (114, 114, 114))
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2))
    return (np.asarray(canvas, dtype=np.float32) / 255.0)[None]   # 1 x H x W x 3


onnx = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
onnx_out = [onnx.run(None, {onnx.get_inputs()[0].name: letterbox(p).transpose(0, 3, 1, 2)})[0] for p in VAL_IMAGES]

for name, path in tflite_paths.items():
    interp = Interpreter(model_path=path)
    interp.allocate_tensors()
    inp, out = interp.get_input_details()[0], interp.get_output_details()[0]
    diffs = []
    for p, ref in zip(VAL_IMAGES, onnx_out):
        interp.set_tensor(inp["index"], letterbox(p))
        interp.invoke()
        diffs.append(np.abs(interp.get_tensor(out["index"]) - ref).max())
    m = YOLO(path, task="detect").val(data=DATA_YAML, imgsz=IMGSZ, verbose=False)
    print(f"{name}: max |diff| vs ONNX {max(diffs):.2e} | mAP50 {m.box.map50:.4f}")
print(f"onnx: mAP50 {YOLO(onnx_path, task='detect').val(data=DATA_YAML, imgsz=IMGSZ, verbose=False).box.map50:.4f}")
