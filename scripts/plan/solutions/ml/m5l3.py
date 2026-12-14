"""A lazy image pipeline, a timer context manager and a retry decorator

Approach:
Each stage is a generator, so nothing runs until the loop asks for the next item and only one batch is in memory at a time: `find_images` yields paths, `load` turns each into an array (faked with NumPy so the script runs anywhere), and `batched` groups 8 at a time with the last batch shorter. `timer` is a `@contextmanager`: code before `yield` runs on entry, the `finally` block runs on exit even if the body raises.
`retry` is a decorator factory: `retry(times=3, delay=0.1)` returns a decorator, which returns the wrapper. `functools.wraps` copies the wrapped function's name and docstring, so logs and tracebacks still say `flaky_download`, not `wrapper`. The test function fails twice and succeeds on the third call. The time printed by the timer varies by machine, so the pipeline's elapsed time is rounded to show only that it ran.

Expected output:
batch 0: 8 images, stacked shape (8, 64, 64, 3)
batch 1: 8 images, stacked shape (8, 64, 64, 3)
batch 2: 4 images, stacked shape (4, 64, 64, 3)
pipeline: done in under 1s
  flaky_download attempt 1 failed: timeout
  flaky_download attempt 2 failed: timeout
downloaded https://example.com/model.onnx
wrapped name: flaky_download | doc: Fails twice, then works.
"""
import functools
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterable, Iterator, TypeVar

import numpy as np

N_IMAGES = 20
BATCH_SIZE = 8
SIZE = (64, 64)
T = TypeVar("T")


def find_images(folder: Path) -> Iterator[Path]:
    yield from sorted(p for p in folder.iterdir() if p.suffix in {".jpg", ".png"})


def load(paths: Iterable[Path]) -> Iterator[np.ndarray]:
    for p in paths:
        seed = int(p.stem.split("_")[1])
        yield np.random.default_rng(seed).integers(0, 255, (*SIZE, 3), dtype=np.uint8)  # stands in for read + resize


def batched(items: Iterable[T], n: int) -> Iterator[list[T]]:
    batch: list[T] = []
    for item in items:
        batch.append(item)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch


@contextmanager
def timer(label: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label}: done in under {max(1, round(time.perf_counter() - start + 0.5))}s")


def retry(times: int = 3, delay: float = 0.1, exceptions: tuple = (Exception,)):
    def decorator(fn: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs) -> T:
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    print(f"  {fn.__name__} attempt {attempt} failed: {e}")
                    if attempt == times:
                        raise
                    time.sleep(delay * 2 ** (attempt - 1))
        return wrapper
    return decorator


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for i in range(N_IMAGES):
        (folder / f"img_{i:03d}.jpg").touch()
    with timer("pipeline"):
        for i, batch in enumerate(batched(load(find_images(folder)), BATCH_SIZE)):
            print(f"batch {i}: {len(batch)} images, stacked shape {np.stack(batch).shape}")

calls = {"n": 0}


@retry(times=3, delay=0.1)
def flaky_download(url: str) -> str:
    """Fails twice, then works."""
    calls["n"] += 1
    if calls["n"] < 3:
        raise ConnectionError("timeout")
    return f"downloaded {url}"


print(flaky_download("https://example.com/model.onnx"))
print("wrapped name:", flaky_download.__name__, "| doc:", flaky_download.__doc__)
