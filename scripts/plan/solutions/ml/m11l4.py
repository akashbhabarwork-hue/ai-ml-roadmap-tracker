"""Vehicle tracking and line counting with ByteTrack

Approach:
The script runs a COCO-pretrained YOLO with ByteTrack on a traffic video, keeps cars, buses, trucks and motorbikes, and counts each track ID once when its centre crosses a horizontal line, as "down" or "up" depending on which side it came from. It runs twice: on every frame, and on every third frame (`VID_STRIDE = 3`) to see how FPS and counts change.
What to expect: every third frame gives close to 3× the FPS, but counts usually drop a little, because fast vehicles move further between processed frames, ByteTrack loses and re-creates some IDs (ID switches), and a vehicle can jump over the line between two processed frames. Checking whether the line was crossed between the previous and current centre (as this script does) rather than "is it on the line now" avoids most of the jump problem. Compare both runs with a manual count of the first two minutes.
Needs `pip install ultralytics` and a video file (for example a public highway clip saved as `traffic.mp4`), so it wasn't run while checking these solutions.
Edge box software pipeline: camera RTSP → decode (hardware decoder) → motion gating (skip still frames) → detector (TensorRT INT8) → tracker (ByteTrack) → line and zone logic (counts, wrong-way, stopped vehicles) → event queue on disk → uplink. Side paths: health heartbeat, scene-change check (camera moved or blacked out), OTA model updates with rollback.
Sent to the cloud each minute per camera: counts per direction and vehicle class, average speed if calibrated, queue length, events with a small evidence crop (not full video), camera health (FPS, dropped frames, temperature), and the model version. That is a few kilobytes a minute instead of megabytes of video.
"""
# verify: skip (needs ultralytics and a traffic video)
import time
from collections import defaultdict

from ultralytics import YOLO

VIDEO = "traffic.mp4"
WEIGHTS = "yolo11n.pt"            # COCO-pretrained
VEHICLE_CLASSES = {2, 3, 5, 7}    # car, motorcycle, bus, truck
LINE_Y_FRACTION = 0.6             # counting line at 60% of the frame height
CONF = 0.3


def count(vid_stride):
    model = YOLO(WEIGHTS)
    last_y = {}
    counted = set()
    counts = defaultdict(int)
    frames = 0
    start = time.perf_counter()
    for result in model.track(source=VIDEO, tracker="bytetrack.yaml", stream=True, conf=CONF,
                              classes=sorted(VEHICLE_CLASSES), vid_stride=vid_stride, verbose=False):
        frames += 1
        line_y = result.orig_shape[0] * LINE_Y_FRACTION
        if result.boxes.id is None:
            continue
        for track_id, (x1, y1, x2, y2) in zip(result.boxes.id.int().tolist(), result.boxes.xyxy.tolist()):
            cy = (y1 + y2) / 2
            prev = last_y.get(track_id)
            if prev is not None and track_id not in counted and (prev - line_y) * (cy - line_y) < 0:
                counts["down" if cy > prev else "up"] += 1
                counted.add(track_id)
            last_y[track_id] = cy
    fps = frames / (time.perf_counter() - start)
    print(f"vid_stride={vid_stride}: {fps:.1f} processed frames/s, counts {dict(counts)}, unique tracks {len(last_y)}")


for stride in (1, 3):
    count(stride)
