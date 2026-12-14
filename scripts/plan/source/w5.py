from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 5: Advanced Python I, types, data model and concurrency",
    "summary": "Move from solid intermediate to senior-level Python: type hints that catch bugs, dataclasses and pydantic, the data model, generators and context managers in depth, and choosing correctly between threads, processes and asyncio. The weekend project is an async batch-inference client.",
    "lessons": [
        lesson(
            "Type hints that pay off: generics, Protocol, TypedDict, mypy",
            ["Annotate functions and classes with modern syntax", "Use generics, Protocol and TypedDict", "Run mypy and fix its errors"],
            """
Type hints don't change runtime behaviour, but a checker (**mypy**, pyright) catches bugs before you run, and IDEs autocomplete better. Modern syntax (Python 3.10+):

```python
def load(path: str, limit: int | None = None) -> list[dict[str, float]]: ...
```

Key tools:
- **Union and Optional**: `int | None`. Narrow before use with `if x is not None:`.
- **Generics**: `def first[T](items: list[T]) -> T` (3.12 syntax) or `T = TypeVar("T")`. The checker keeps track of the element type.
- **Protocol** (structural typing, "duck typing with types"): define the methods you need; any class that has them fits, no inheritance required.
```python
class Predictor(Protocol):
    def predict(self, x: np.ndarray) -> np.ndarray: ...
```
  Your function then accepts sklearn models, ONNX wrappers or test fakes alike.
- **TypedDict** for dict-shaped data with known keys (JSON payloads). **Literal["fp16", "int8"]** for fixed string choices. **Callable[[int], str]** for functions. **Final** for constants.
- `typing.cast` and `# type: ignore[code]` are escape hatches; use sparingly.

Run `mypy --strict src/` in CI. Start lenient on old code and tighten module by module.
""",
            ["Hints are checked by mypy/pyright, not at runtime", "Use X | None and narrow before use", "Protocol = structural typing, great for model interfaces", "TypedDict for JSON-like dicts, Literal for fixed choices"],
            [res("Python docs: typing", "https://docs.python.org/3/library/typing.html", "docs"), res("mypy documentation", "https://mypy.readthedocs.io/en/stable/", "docs")],
            """
Take one real script from your work (for example plate post-processing or data loading). Add full type hints, define a `Predictor` Protocol and a `Detection` TypedDict for box outputs, and use `Literal` for precision modes. Run `mypy --strict` and fix every error. Note one real bug or unclear spot it found.
""",
            [
                q("What does a Protocol check?", ["That a class inherits from it", "That a class has the required methods and signatures", "Runtime types only", "Nothing"], 1, "Protocols are structural: matching shape is enough."),
                q("Do type hints slow down or change program behaviour?", ["Yes, they are enforced at runtime", "No, they're ignored at runtime unless a library reads them", "Only in loops", "Only for classes"], 1, "Python doesn't enforce annotations; tools like mypy or pydantic use them."),
                q("Best type for a JSON payload with fixed keys 'x1', 'y1', 'score'?", ["dict[str, Any]", "TypedDict", "list", "tuple[Any]"], 1, "TypedDict describes the keys and value types."),
            ],
            [card("Protocol vs ABC", "Protocol: structural, no inheritance needed. ABC: nominal, classes must subclass it."), card("How to narrow an Optional", "Check `if x is not None:` (or isinstance) before using it; the checker then treats x as non-None."), card("Literal type", "Restricts a value to listed constants, e.g. Literal['fp16', 'int8'].")],
        ),
        lesson(
            "dataclasses, pydantic and the Python data model",
            ["Choose between dataclass, NamedTuple and pydantic", "Implement dunder methods for a custom class", "Use __slots__, frozen and properties well"],
            """
**dataclasses** generate `__init__`, `__repr__` and `__eq__` from annotated fields. Options: `frozen=True` (immutable and hashable), `slots=True` (less memory, faster attribute access), `field(default_factory=list)` for mutable defaults (never `x: list = []`), `__post_init__` for checks.

**pydantic** models also **validate and coerce** input at runtime: `"3"` becomes `3` for an `int` field, bad input raises a clear error. Use it at boundaries: API requests (FastAPI uses it), config files, model metadata. Use dataclasses inside your code where data is already trusted, because they're lighter.

**The data model** is how your objects plug into Python syntax:
- `__repr__` (for developers) vs `__str__` (for users).
- `__len__`, `__getitem__`, `__iter__` make a container that works with `len()`, indexing and `for`. A PyTorch `Dataset` is exactly this.
- `__eq__` and `__hash__`: objects used as dict keys need both, consistent with each other.
- `__enter__` / `__exit__` for `with`; `__call__` makes instances callable (that's how `model(x)` works in PyTorch).
- Operators: `__add__`, `__lt__` (use `functools.total_ordering`).

`@property` gives computed attributes with attribute syntax; `@classmethod` makes alternative constructors (`Box.from_xywh(...)`); `@staticmethod` is a plain function namespaced in the class.
""",
            ["dataclass for internal data, pydantic for validated boundaries", "Never use a mutable default; use default_factory", "Dunder methods let objects work with len, for, with, ==, ()", "__eq__ and __hash__ must agree"],
            [res("Python docs: dataclasses", "https://docs.python.org/3/library/dataclasses.html", "docs"), res("Pydantic documentation", "https://docs.pydantic.dev/latest/", "docs")],
            """
Write a frozen, slotted `Box` dataclass (x1, y1, x2, y2, score, label) with `area` and `iou(other)` methods, `from_xywh` classmethod and `__lt__` by score. Write a `Detections` container with `__len__`, `__iter__`, `__getitem__` and a `filter(min_score)` method. Then write a pydantic `InferenceRequest` model and show what error you get for a negative image width.
""",
            [
                q("What's wrong with `def f(items: list = []):`?", ["Nothing", "The same list object is shared across calls", "Lists can't be defaults by syntax", "It's slower"], 1, "Default values are created once at definition time."),
                q("What makes `model(x)` work on a PyTorch module?", ["__init__", "__call__", "__iter__", "__repr__"], 1, "nn.Module defines __call__, which runs hooks and forward()."),
                q("When is pydantic a better fit than a dataclass?", ["For hot inner loops", "For validating untrusted input at an API or config boundary", "For immutable constants only", "Never"], 1, "It validates and coerces types at runtime with clear errors."),
            ],
            [card("Mutable default in a dataclass", "Use field(default_factory=list), never a literal [] or {}."), card("Rule for __eq__ and __hash__", "Objects that compare equal must have equal hashes; frozen dataclasses get both automatically."), card("classmethod vs staticmethod", "classmethod receives the class (good for alternative constructors); staticmethod receives nothing extra.")],
        ),
        lesson(
            "Generators, iterators, context managers and decorators in depth",
            ["Build lazy pipelines with generators and yield from", "Write context managers with contextlib", "Write decorators with arguments that preserve metadata"],
            """
You already know generators produce values lazily. Going deeper:
- An **iterable** has `__iter__`; an **iterator** has `__next__` and is consumed once. A generator function returns an iterator.
- **Pipelines**: chain generators so data streams through without loading everything, e.g. `frames = read_video(p)`, `crops = (crop(f) for f in frames)`, `batches = batched(crops, 32)` (`itertools.batched` in 3.12).
- `yield from sub()` delegates to another generator.
- `itertools` is worth knowing: `islice`, `chain`, `groupby` (needs sorted input), `tee`, `accumulate`.

**Context managers** guarantee cleanup even on errors. The quickest way:
```python
from contextlib import contextmanager
@contextmanager
def timer(name):
    t = time.perf_counter()
    try:
        yield
    finally:
        print(name, time.perf_counter() - t)
```
Also `contextlib.ExitStack` for a variable number of resources and `suppress` for expected exceptions.

**Decorators with arguments** need three layers, and **`functools.wraps`** keeps the wrapped function's name and docstring (otherwise logging and debugging show `wrapper`):
```python
def retry(times=3):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(times):
                try: return fn(*args, **kwargs)
                except Exception:
                    if i == times - 1: raise
        return wrapper
    return deco
```
`functools.lru_cache` and `cache` memoise pure functions.
""",
            ["Iterators are consumed once; generators make lazy pipelines", "yield from delegates to a sub-generator", "@contextmanager with try/finally guarantees cleanup", "Decorator with args = three layers + functools.wraps"],
            [res("Python docs: contextlib", "https://docs.python.org/3/library/contextlib.html", "docs"), res("Python docs: itertools", "https://docs.python.org/3/library/itertools.html", "docs")],
            """
Write a lazy pipeline: a generator that reads image paths from a folder, one that loads and resizes each (or fakes it with NumPy), and a `batched` generator yielding lists of 8. Wrap the loop in your `timer` context manager. Then write `@retry(times=3, delay=0.1)` with `functools.wraps` and test it on a function that fails twice then succeeds. Print `fn.__name__` to confirm wraps worked.
""",
            [
                q("What happens if you iterate a generator twice?", ["It restarts", "The second loop yields nothing", "It raises immediately", "It doubles the output"], 1, "Generators are iterators and are exhausted after one pass."),
                q("Why use functools.wraps in a decorator?", ["It speeds up the function", "It copies the wrapped function's name, docstring and metadata", "It catches exceptions", "It's required syntax"], 1, "Without it, introspection and logs show the wrapper."),
                q("In a @contextmanager function, why wrap yield in try/finally?", ["For speed", "So cleanup runs even if the with-block raises", "To return a value", "To make it a generator"], 1, "The exception is thrown at the yield point; finally guarantees cleanup."),
            ],
            [card("Iterable vs iterator", "Iterable has __iter__ (can be looped many times, e.g. list). Iterator has __next__ and is consumed once (e.g. generator)."), card("Decorator with arguments: structure", "Outer function takes the args, returns a decorator that takes fn, which returns a wrapper; use functools.wraps(fn)."), card("When use ExitStack?", "When the number of context managers is decided at runtime.")],
        ),
        lesson(
            "Concurrency: the GIL, threads, processes and asyncio",
            ["Explain the GIL and what it blocks", "Choose threads, processes or asyncio for a workload", "Use concurrent.futures for simple parallelism"],
            """
In CPython, the **GIL (global interpreter lock)** lets only one thread run Python bytecode at a time. Two consequences:
- **CPU-bound pure Python** (loops, parsing) does **not** speed up with threads. Use **multiprocessing** / `ProcessPoolExecutor`: separate processes, separate GILs, at the cost of pickling data between them and higher memory.
- **I/O-bound** work (network calls, disk, waiting on a model server) **does** speed up with threads, because the GIL is released while waiting.
- NumPy, PyTorch and OpenCV release the GIL inside their C code, so threads can help there too.

(Python 3.13 added an experimental free-threaded build without the GIL; most production code still assumes the GIL.)

**asyncio** runs many I/O tasks on **one thread** with cooperative switching at each `await`. It scales to thousands of concurrent connections with low overhead, ideal for API servers and HTTP clients. But one blocking call (`time.sleep`, `requests.get`, heavy CPU) freezes every task.

Rule of thumb:
| Workload | Use |
|---|---|
| Many network calls, simple code | `ThreadPoolExecutor` |
| Thousands of connections, async libraries available | `asyncio` |
| CPU-heavy Python | `ProcessPoolExecutor` |
| Heavy numeric | vectorise with NumPy/PyTorch first |

`concurrent.futures` gives one API for both pools: `executor.map(fn, items)` or `submit` + `as_completed`. In PyTorch, `DataLoader(num_workers=4)` uses worker processes for exactly this reason.
""",
            ["GIL: one thread runs Python bytecode at a time", "Threads help I/O-bound work, not CPU-bound Python", "Processes for CPU-bound Python; asyncio for many concurrent I/O tasks", "One blocking call stalls the whole event loop"],
            [res("Python docs: concurrent.futures", "https://docs.python.org/3/library/concurrent.futures.html", "docs"), yt("Corey Schafer: Python threading and multiprocessing", "corey schafer python threading tutorial")],
            """
Write two tasks: `io_task` (sleep 0.5 s, simulating an HTTP call) and `cpu_task` (sum of squares to 5 million in pure Python). Time 8 of each run sequentially, with `ThreadPoolExecutor(8)` and with `ProcessPoolExecutor(8)`. Fill in a 3×2 table and explain each result in one sentence using the GIL.
""",
            [
                q("8 pure-Python CPU tasks with 8 threads in CPython. Speed-up?", ["About 8×", "About 1× (no real gain)", "About 2×", "Slower than 0.1×"], 1, "The GIL serialises Python bytecode across threads."),
                q("Best fit for 5,000 concurrent HTTP requests to an inference API?", ["multiprocessing with 5,000 processes", "asyncio with an async HTTP client and a concurrency limit", "A single for-loop", "threading with no limit"], 1, "asyncio handles many waiting connections cheaply on one thread."),
                q("Why can threads speed up OpenCV or NumPy-heavy code?", ["They bypass Python entirely", "Those libraries release the GIL inside C code", "The GIL doesn't exist for arrays", "They use processes internally"], 1, "Native code can run in parallel once the GIL is released."),
            ],
            [card("What is the GIL?", "A lock in CPython that lets one thread execute Python bytecode at a time. Released during I/O and in many C extensions."), card("Threads vs processes vs asyncio", "Threads: I/O-bound, simple. Processes: CPU-bound Python. asyncio: very many concurrent I/O tasks on one thread."), card("Why does DataLoader use num_workers processes?", "Decoding and augmenting images in Python is CPU-bound; processes avoid the GIL.")],
        ),
        lesson(
            "asyncio in practice: tasks, limits, timeouts",
            ["Write async functions and run them concurrently", "Limit concurrency and add timeouts and retries", "Avoid blocking the event loop"],
            """
Basics: `async def` defines a coroutine; `await` pauses it until the awaited thing is ready; `asyncio.run(main())` starts the loop.

**Running things concurrently**
```python
results = await asyncio.gather(*(fetch(u) for u in urls))
```
or, in 3.11+, a **TaskGroup**, which cancels the remaining tasks if one fails:
```python
async with asyncio.TaskGroup() as tg:
    tasks = [tg.create_task(fetch(u)) for u in urls]
```

**Limit concurrency** so you don't overwhelm a server:
```python
sem = asyncio.Semaphore(16)
async def fetch(u):
    async with sem:
        ...
```

**Timeouts**: `async with asyncio.timeout(5):` (3.11+) or `asyncio.wait_for(coro, 5)`. Add **retries with exponential backoff and jitter** for transient errors (429, 503), not for 4xx client errors.

**Don't block the loop**: use async libraries (`httpx.AsyncClient`, `aiofiles`), and push blocking or CPU work to a thread with `await asyncio.to_thread(fn, x)` or to a process pool via `loop.run_in_executor`.

**Queues** (`asyncio.Queue`) give producer-consumer pipelines: a producer reads images, N workers send them to the model server, a writer saves results.

In FastAPI, `async def` endpoints must not call blocking code directly; a plain `def` endpoint is run in a thread pool automatically.
""",
            ["gather or TaskGroup to run coroutines concurrently", "Semaphore to cap in-flight requests", "asyncio.timeout + retries with backoff and jitter", "Blocking code goes to asyncio.to_thread"],
            [res("Python docs: asyncio", "https://docs.python.org/3/library/asyncio.html", "docs"), res("HTTPX: Async support", "https://www.python-httpx.org/async/", "docs")],
            """
Write an async script that "processes" 200 fake jobs, each `await asyncio.sleep(random.uniform(0.05, 0.3))` with a 10% chance of raising. Cap concurrency at 20 with a Semaphore, add a 0.25 s timeout per job, retry failures up to 3 times with exponential backoff, and collect successes and final failures. Print total time and compare with running them one by one.
""",
            [
                q("You call time.sleep(2) inside an async def endpoint. Effect?", ["Only that request waits", "The whole event loop is blocked for 2 seconds", "Nothing", "It raises an error"], 1, "time.sleep blocks the single thread running the loop. Use await asyncio.sleep."),
                q("How do you limit to 10 concurrent requests in asyncio?", ["asyncio.Lock", "asyncio.Semaphore(10)", "time.sleep", "A list of 10"], 1, "A semaphore allows up to N holders at once."),
                q("What happens in a TaskGroup when one task raises?", ["Others keep running and the error is ignored", "The other tasks are cancelled and the error is raised", "The program exits silently", "It retries automatically"], 1, "TaskGroup gives structured concurrency with cancellation."),
            ],
            [card("Run blocking code from async", "await asyncio.to_thread(fn, *args), or loop.run_in_executor with a process pool for CPU work."), card("Retry policy for HTTP calls", "Retry transient errors (timeouts, 429, 5xx) with exponential backoff and jitter; don't retry most 4xx."), card("gather vs TaskGroup", "gather collects results (optionally return_exceptions=True); TaskGroup cancels siblings on failure (structured concurrency).")],
        ),
        mock(
            "Interview practice: Python depth mock",
            "Senior-level Python questions. Your basics are solid; aim for precise answers with a short code example for each.",
            [
                "Explain the GIL. When does multithreading help in Python and when doesn't it?",
                "When would you use asyncio instead of threads?",
                "What's the difference between a dataclass and a pydantic model?",
                "Write a decorator that retries a function with exponential backoff.",
                "What's the difference between an iterable and an iterator? How does a generator fit?",
                "What is a Protocol and why is it useful in ML code?",
                "What does `__slots__` do?",
            ],
            [
                card("Q: The GIL?", "A CPython lock letting one thread execute bytecode at a time. Threads help I/O-bound work and code in C extensions that release it; for CPU-bound Python use processes (or vectorise)."),
                card("Q: asyncio vs threads?", "asyncio: thousands of concurrent I/O tasks on one thread with low overhead, needs async libraries and no blocking calls. Threads: simpler with blocking libraries, but heavier per task."),
                card("Q: dataclass vs pydantic?", "dataclass generates boilerplate, no validation, lightweight, for internal data. pydantic validates and coerces at runtime, for untrusted boundaries like APIs and configs."),
                card("Q: Iterable vs iterator?", "Iterable has __iter__ returning a fresh iterator each time; iterator has __next__ and is consumed once. A generator function returns an iterator that computes values lazily."),
                card("Q: Protocol in ML code?", "Structural interface, e.g. Predictor with predict(x). Any model wrapper (sklearn, ONNX, mock) fits without inheritance, which keeps code decoupled and testable."),
                card("Q: __slots__?", "Declares fixed attributes so instances don't carry a __dict__: less memory, slightly faster access, no new attributes at runtime."),
            ],
            [
                q("Which runs CPU-heavy pure Python in parallel on 8 cores?", ["ThreadPoolExecutor", "ProcessPoolExecutor", "asyncio.gather", "A generator"], 1, "Separate processes each have their own GIL."),
                q("Which keyword delegates iteration to a sub-generator?", ["await", "yield from", "return", "async for"], 1, "yield from passes through values from another iterable."),
                q("What does @functools.lru_cache require of arguments?", ["They must be lists", "They must be hashable", "They must be numbers", "Nothing"], 1, "Arguments form the cache key."),
            ],
            [res("Real Python: Python interview questions and tutorials", "https://realpython.com/", "article")],
        ),
    ],
    "project": {
        "title": "Async batch-inference client",
        "brief": "Build a typed, tested async client that sends thousands of images to an inference API with a concurrency cap, timeouts and retries, writing results to JSONL. It's the kind of tool you'd use against your own plate model service in Week 7.",
        "steps": [
            "Write a tiny fake inference server with FastAPI that sleeps a random 50 to 300 ms and fails 5% of the time with 503.",
            "Write the client with httpx.AsyncClient: an asyncio.Queue of image paths, N worker tasks, a Semaphore, per-request timeout and exponential backoff with jitter.",
            "Use dataclasses or pydantic for request and result types and full type hints; make mypy --strict pass.",
            "Stream results to a JSONL file and print throughput (images per second) and p50/p95 latency at the end.",
            "Compare throughput at concurrency 1, 8, 32 and 128 in a small table.",
            "Push to GitHub with a README and record a 2-minute explanation of the design choices.",
        ],
    },
}
