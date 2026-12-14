"""asyncio with a concurrency limit, timeouts and retries

Approach:
- `asyncio.Semaphore(20)` caps how many jobs are in flight; the other jobs wait at `async with sem`.
- `asyncio.wait_for(job, 0.25)` cancels a job that runs too long and raises `TimeoutError`. Jobs sleep 0.05 to 0.3 s, so about a fifth of attempts time out, and 10% raise an error.
- Each failure is retried up to 3 times with exponential backoff (0.05, 0.1, 0.2 s) plus a little jitter so retries don't all fire at once.
- `asyncio.gather` runs everything and returns results in input order. Errors are turned into results, so one failure doesn't cancel the rest.
With 20 at a time, 200 jobs take a few seconds; one by one they'd take the sum of every attempt's duration plus backoff, which the script reports as an estimate (about 50 s in the run used to write this) instead of actually waiting that long. Set `RUN_SEQUENTIAL = True` to measure it. Results vary run to run because the jobs are random.
"""
import asyncio
import random
import time

N_JOBS = 200
CONCURRENCY = 20
TIMEOUT_S = 0.25
MAX_ATTEMPTS = 3
FAIL_RATE = 0.10
BASE_BACKOFF_S = 0.05
RUN_SEQUENTIAL = False

busy_time = 0.0  # time spent in job attempts and backoff, i.e. what a one-by-one run would take


async def fake_job(job_id: int) -> str:
    duration = random.uniform(0.05, 0.3)
    await asyncio.sleep(duration)
    if random.random() < FAIL_RATE:
        raise RuntimeError(f"job {job_id} failed")
    return f"job {job_id} ok"


async def run_with_retry(job_id: int, sem: asyncio.Semaphore) -> tuple[int, str, int]:
    global busy_time
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.perf_counter()
        try:
            async with sem:
                start = time.perf_counter()
                result = await asyncio.wait_for(fake_job(job_id), TIMEOUT_S)
            busy_time += time.perf_counter() - start
            return job_id, result, attempt
        except (asyncio.TimeoutError, RuntimeError) as e:
            busy_time += time.perf_counter() - start
            if attempt == MAX_ATTEMPTS:
                return job_id, f"FAILED: {type(e).__name__}", attempt
            backoff = BASE_BACKOFF_S * 2 ** (attempt - 1) + random.uniform(0, 0.01)
            busy_time += backoff
            await asyncio.sleep(backoff)


async def main(concurrency: int) -> None:
    sem = asyncio.Semaphore(concurrency)
    start = time.perf_counter()
    results = await asyncio.gather(*(run_with_retry(i, sem) for i in range(N_JOBS)))
    took = time.perf_counter() - start
    ok = [r for r in results if not r[1].startswith("FAILED")]
    retried = sum(1 for r in ok if r[2] > 1)
    print(f"concurrency {concurrency}: {len(ok)} succeeded ({retried} after a retry), "
          f"{N_JOBS - len(ok)} failed after {MAX_ATTEMPTS} attempts, total {took:.1f}s")


asyncio.run(main(CONCURRENCY))
print(f"one by one would take about {busy_time:.0f}s")
if RUN_SEQUENTIAL:
    asyncio.run(main(1))
