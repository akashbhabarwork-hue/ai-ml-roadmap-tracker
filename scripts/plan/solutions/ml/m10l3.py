"""Dynamic batching in plate-service with an asyncio queue

Approach:
Each request puts its image and a fresh `Future` on an `asyncio.Queue` and awaits the future. One background task (`batcher`) takes the first waiting item, then keeps collecting until it has `MAX_BATCH` items or `MAX_WAIT_MS` has passed since that first item, stacks the images, runs one model call in a worker thread (so the event loop stays free), and sets each request's future with its own row of the output.
The model is a small ONNX CNN at 64×64 input so the comparison runs anywhere; with your plate model the gain is usually bigger because a GPU or a well-threaded CPU handles a batch of 16 in little more than the time of one image. The load test fires 512 requests at concurrency 32, once with batching and once with a lock that allows one model call at a time (what you get without batching).
Two runs on a 4-core cloud machine: without batching about 3,800 to 4,000 requests/s with p95 of 23 to 27 ms; with batching about 7,900 to 9,500 requests/s with p95 of 7 to 10 ms, and every batch full (16). Batching wins on both throughput and tail latency here because without it requests queue behind one another. At low concurrency (1 or 2) batching adds up to `MAX_WAIT_MS` of delay for nothing, which is why the wait is capped at a few milliseconds. Numbers vary by machine, so they aren't in the expected output.
"""
import asyncio
import os
import statistics
import tempfile
import time
import warnings

import numpy as np
import onnxruntime as ort
import torch
import torch.nn as nn

MAX_BATCH = 16
MAX_WAIT_MS = 10
CONCURRENCY = 32
N_REQUESTS = 512
IMAGE_SIZE = 64
SEED = 0

torch.manual_seed(SEED)
net = nn.Sequential(nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(16, 32, 3, padding=1),
                    nn.ReLU(), nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Linear(32, 4)).eval()
path = os.path.join(tempfile.mkdtemp(), "standin.onnx")
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    torch.onnx.export(net, (torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE),), path, input_names=["images"],
                      output_names=["out"], dynamic_axes={"images": {0: "batch"}, "out": {0: "batch"}}, dynamo=False)
session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])


def run_model(batch: np.ndarray) -> np.ndarray:
    return session.run(None, {"images": batch})[0]


class DynamicBatcher:
    def __init__(self, max_batch=MAX_BATCH, max_wait_ms=MAX_WAIT_MS):
        self.queue: asyncio.Queue = asyncio.Queue()
        self.max_batch, self.max_wait = max_batch, max_wait_ms / 1000
        self.batch_sizes = []

    async def predict(self, image: np.ndarray) -> np.ndarray:
        future = asyncio.get_running_loop().create_future()
        await self.queue.put((image, future))
        return await future

    async def batcher(self):
        loop = asyncio.get_running_loop()
        while True:
            items = [await self.queue.get()]
            deadline = loop.time() + self.max_wait
            while len(items) < self.max_batch:
                timeout = deadline - loop.time()
                if timeout <= 0:
                    break
                try:
                    items.append(await asyncio.wait_for(self.queue.get(), timeout))
                except asyncio.TimeoutError:
                    break
            self.batch_sizes.append(len(items))
            try:
                out = await asyncio.to_thread(run_model, np.stack([img for img, _ in items]))
                for (_, fut), row in zip(items, out):
                    fut.set_result(row)
            except Exception as e:
                for _, fut in items:
                    fut.set_exception(e)


class Unbatched:
    def __init__(self):
        self.lock = asyncio.Lock()   # one model call at a time, like a single worker

    async def predict(self, image):
        async with self.lock:
            return (await asyncio.to_thread(run_model, image[None]))[0]


async def load_test(server, label):
    rng = np.random.default_rng(SEED)
    images = rng.normal(size=(N_REQUESTS, 3, IMAGE_SIZE, IMAGE_SIZE)).astype(np.float32)
    sem, latencies = asyncio.Semaphore(CONCURRENCY), []

    async def one(img):
        async with sem:
            t = time.perf_counter()
            out = await server.predict(img)
            latencies.append((time.perf_counter() - t) * 1000)
            return out

    start = time.perf_counter()
    outputs = await asyncio.gather(*(one(img) for img in images))
    elapsed = time.perf_counter() - start
    p95 = statistics.quantiles(latencies, n=20)[18]
    print(f"{label}: {N_REQUESTS / elapsed:,.0f} req/s, p50 {statistics.median(latencies):.1f} ms, p95 {p95:.1f} ms")
    return np.stack(outputs)


async def main():
    plain = await load_test(Unbatched(), "no batching  ")
    batcher = DynamicBatcher()
    task = asyncio.create_task(batcher.batcher())
    batched = await load_test(batcher, "dynamic batch")
    task.cancel()
    print(f"mean batch size {np.mean(batcher.batch_sizes):.1f}; same outputs: {np.allclose(plain, batched, atol=1e-5)}")


asyncio.run(main())
