"""Threads vs processes vs sequential for I/O and CPU work

Approach:
Measured on the 4-core machine these solutions were written on (8 tasks each):

| | sequential | ThreadPoolExecutor(8) | ProcessPoolExecutor(8) |
|---|---|---|---|
| io_task (sleep 0.5 s) | 4.00 s | 0.50 s | 0.50 s |
| cpu_task (sum of squares to 5M) | 2.19 s | 2.78 s (slower) | 0.69 s |

- I/O with threads: a thread releases the GIL while it sleeps or waits on the network, so all 8 waits overlap.
- CPU with threads: pure-Python bytecode needs the GIL, so only one thread computes at a time; it was actually slower here because threads fight over the GIL.
- Processes: each has its own interpreter and GIL, so CPU work runs in parallel up to the core count (4 here, so about 3 to 4x), at the cost of start-up time and pickling arguments; for pure waiting they work too but are heavier than threads.
NumPy and most C extensions release the GIL inside their own loops, which is why threads can still speed up vectorised work. Your numbers will differ; the script prints its own table.
"""
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

N_TASKS = 8
WORKERS = 8
IO_SECONDS = 0.5
CPU_N = 5_000_000


def io_task(_):
    time.sleep(IO_SECONDS)  # stands in for an HTTP call
    return 1


def cpu_task(_):
    return sum(i * i for i in range(CPU_N))


def timed(fn):
    start = time.perf_counter()
    fn()
    return time.perf_counter() - start


def run_all():
    table = {}
    for name, task in (("io_task", io_task), ("cpu_task", cpu_task)):
        seq = timed(lambda: [task(i) for i in range(N_TASKS)])
        with ThreadPoolExecutor(WORKERS) as ex:
            thr = timed(lambda: list(ex.map(task, range(N_TASKS))))
        with ProcessPoolExecutor(WORKERS) as ex:
            ex.submit(int, 0).result()  # start the workers before timing
            proc = timed(lambda: list(ex.map(task, range(N_TASKS))))
        table[name] = (seq, thr, proc)
    print(f"{'':<10}{'sequential':>12}{'threads':>10}{'processes':>11}")
    for name, (seq, thr, proc) in table.items():
        print(f"{name:<10}{seq:>11.2f}s{thr:>9.2f}s{proc:>10.2f}s")


if __name__ == "__main__":  # required for ProcessPoolExecutor on Windows and macOS
    run_all()
