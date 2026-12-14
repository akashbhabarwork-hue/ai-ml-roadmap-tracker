"""plate-service with FastAPI, tests and a latency check

Approach:
Endpoints:
- `/health` (liveness): the process is up. It never touches the model, so the orchestrator doesn't kill a pod that is only busy.
- `/ready` (readiness): the model is loaded and has run a warm-up. Traffic is sent only after this returns 200.
- `/version`: model version and git hash, so every response can be traced to the exact build.
- `/detect`: reads the uploaded image, runs the model, applies the shared post-processing and returns JSON boxes.
The model is loaded once in the `lifespan` handler, not per request. `TestClient` runs the app in-process, so the two tests need no server. The fake model returns fixed boxes, so the service code runs without the ONNX file; in the real service it wraps `onnxruntime.InferenceSession` and platekit's NMS.
The load test uses an async client with an in-process transport. Latencies depend on the machine and include no network, so they're printed but not part of the expected output; against a real server (`uvicorn app:app`) use the Week 5 async client with `httpx.AsyncClient(base_url="http://127.0.0.1:8000")`. Expect p50 to stay flat as concurrency rises while the CPU has spare cores, then p95 to climb as requests queue; that queue is what Week 10's dynamic batching addresses. Needs `pip install fastapi httpx python-multipart`.
"""
import asyncio
import io
import os
import statistics
import time
from contextlib import asynccontextmanager

import httpx
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.testclient import TestClient

MODEL_VERSION = "plate-det-2026.01.27"
GIT_HASH = os.environ.get("GIT_HASH", "dev")
CONF_THRESHOLD = 0.5
CONCURRENCY_LEVELS = [1, 4, 16]
REQUESTS_PER_LEVEL = 64


class FakePlateModel:
    """Stands in for an onnxruntime session plus platekit post-processing."""

    def __call__(self, image_bytes: bytes) -> list[dict]:
        if not image_bytes:
            raise ValueError("empty image")
        rng = np.random.default_rng(len(image_bytes))
        time.sleep(0.002)  # pretend inference
        raw = [(10, 20, 110, 50, 0.93), (200, 40, 260, 60, 0.31), (300, 80, 380, 110, float(rng.uniform(0.5, 0.9)))]
        return [{"box": [x1, y1, x2, y2], "score": round(s, 3)} for x1, y1, x2, y2, s in raw if s >= CONF_THRESHOLD]


state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["model"] = FakePlateModel()   # load once
    state["model"](b"warmup")           # warm-up run before reporting ready
    state["ready"] = True
    yield
    state.clear()


app = FastAPI(title="plate-service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    if not state.get("ready"):
        raise HTTPException(503, "model not loaded")
    return {"status": "ready"}


@app.get("/version")
def version():
    return {"model_version": MODEL_VERSION, "git_hash": GIT_HASH}


@app.post("/detect")
async def detect(image: UploadFile = File(...)):
    data = await image.read()
    try:
        boxes = await asyncio.to_thread(state["model"], data)  # keep the event loop free
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"boxes": boxes, "model_version": MODEL_VERSION}


def test_health_and_version():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/ready").status_code == 200
        assert client.get("/version").json()["model_version"] == MODEL_VERSION


def test_detect_returns_boxes_and_rejects_empty():
    with TestClient(app) as client:
        r = client.post("/detect", files={"image": ("car.jpg", b"\xff\xd8fakejpeg", "image/jpeg")})
        assert r.status_code == 200
        body = r.json()
        assert all(b["score"] >= CONF_THRESHOLD for b in body["boxes"]) and len(body["boxes"]) >= 1
        assert client.post("/detect", files={"image": ("e.jpg", b"", "image/jpeg")}).status_code == 400


async def load_test():
    transport = httpx.ASGITransport(app=app)
    async with lifespan(app), httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for conc in CONCURRENCY_LEVELS:
            sem, lat = asyncio.Semaphore(conc), []

            async def one(i):
                async with sem:
                    t = time.perf_counter()
                    r = await client.post("/detect", files={"image": (f"{i}.jpg", b"x" * (100 + i), "image/jpeg")})
                    r.raise_for_status()
                    lat.append((time.perf_counter() - t) * 1000)

            await asyncio.gather(*(one(i) for i in range(REQUESTS_PER_LEVEL)))
            q = statistics.quantiles(lat, n=20)
            print(f"concurrency {conc:>2}: p50 {statistics.median(lat):.1f} ms  p95 {q[18]:.1f} ms")


if __name__ == "__main__":
    test_health_and_version()
    test_detect_returns_boxes_and_rejects_empty()
    print("2 tests passed")
    asyncio.run(load_test())
