from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 6: Advanced Python II, testing, packaging and quality",
    "summary": "Write Python other engineers trust: pytest with fixtures and parametrize, testing ML code, packaging with pyproject.toml, linting, logging and config, and profiling slow code. The weekend project packages your detection utilities with tests and CI.",
    "lessons": [
        lesson(
            "pytest: tests, fixtures and parametrize",
            ["Write clear unit tests with plain asserts", "Use fixtures for setup and tmp_path for files", "Use parametrize to cover many cases"],
            """
pytest finds files named `test_*.py` and functions named `test_*`, and uses plain `assert` with readable failure output.

```python
import pytest

@pytest.fixture
def boxes():
    return np.array([[0, 0, 10, 10], [5, 0, 15, 10]], dtype=float)

@pytest.mark.parametrize("a,b,expected", [
    ([0, 0, 10, 10], [0, 0, 10, 10], 1.0),
    ([0, 0, 10, 10], [20, 20, 30, 30], 0.0),
    ([0, 0, 10, 10], [5, 0, 15, 10], 1 / 3),
])
def test_iou(a, b, expected):
    assert iou(a, b) == pytest.approx(expected)
```

- **Fixtures** provide setup; a test asks for one by naming it as an argument. Scope can be `function` (default), `module` or `session` (for an expensive model load). `yield` in a fixture gives teardown.
- Built-in fixtures: `tmp_path` (a fresh temp directory), `monkeypatch` (set env vars or patch attributes), `capsys` (capture output).
- `pytest.approx` for floats; `pytest.raises(ValueError, match="...")` for expected errors.
- Shared fixtures go in `conftest.py`.
- Markers like `@pytest.mark.slow` let you skip heavy tests locally with `-m "not slow"`.

Good tests are **fast, independent and deterministic**: no network, fixed random seeds, no order dependence. Test behaviour through the public interface, plus edge cases: empty input, one element, wrong shapes.
""",
            ["Plain assert, files named test_*.py", "Fixtures for setup; tmp_path, monkeypatch built in", "parametrize for many cases; approx for floats", "Fast, independent, deterministic tests"],
            [res("pytest: How to use fixtures", "https://docs.pytest.org/en/stable/how-to/fixtures.html", "docs"), res("pytest: Parametrizing tests", "https://docs.pytest.org/en/stable/how-to/parametrize.html", "docs")],
            """
Take the `iou` and `average_precision` functions you wrote in Week 2. Write a `tests/` folder with parametrized IoU tests (identical, disjoint, contained, touching edges), a fixture of sample detections, a test that `pytest.raises` on a malformed box, and a test that writes and reads a JSON report in `tmp_path`. Run `pytest -q` and get it green.
""",
            [
                q("How does a test get a fixture?", ["By importing it", "By naming it as a function argument", "With a global variable", "By calling it directly"], 1, "pytest injects fixtures by parameter name."),
                q("Which assertion is right for float results?", ["assert x == 0.333", "assert x == pytest.approx(1/3)", "assert round(x) == 0", "assert str(x) == '0.333'"], 1, "approx handles floating-point tolerance."),
                q("A model-loading fixture takes 20 s. Which scope avoids reloading it for every test?", ["function", "session", "class only", "none"], 1, "Session scope creates it once per test run."),
            ],
            [card("What is conftest.py for?", "Shared fixtures and hooks, automatically available to tests in that directory and below."), card("Three built-in pytest fixtures", "tmp_path (temp dir), monkeypatch (patch env/attributes), capsys (capture stdout/stderr)."), card("Qualities of a good unit test", "Fast, independent, deterministic, tests behaviour not implementation, covers edge cases.")],
        ),
        lesson(
            "Testing ML code: mocks, shapes, determinism and property tests",
            ["Mock external services and slow dependencies", "Write useful tests for ML pipelines and models", "Use property-based testing with Hypothesis"],
            """
ML code is hard to unit-test because outputs are numbers, not exact answers. Test what *must* be true:

- **Shapes and dtypes**: the model returns (N, 6) boxes for N inputs, float32, no NaNs.
- **Invariants**: IoU is symmetric and in [0, 1]; NMS never returns more boxes than it got; normalisation then denormalisation returns the input.
- **Pre/post-processing parity**: the Android pipeline's resize and letterbox match the Python training pipeline on a fixed image (a classic source of silent accuracy loss).
- **Overfit a tiny batch** as a smoke test: loss falls below a threshold in 50 steps.
- **Determinism**: with fixed seeds, two runs give the same output.
- **Golden tests / regression tests**: store the outputs for 10 reference images; fail if mAP or boxes drift beyond a tolerance after a refactor or export.

**Mocking** replaces slow or external parts: `unittest.mock.patch` or pytest's `monkeypatch` for an HTTP client, a cloud bucket, or a model so you can test the surrounding logic. Prefer injecting dependencies (pass a `Predictor` Protocol in), which makes a fake easy without patching.

**Property-based testing** with **Hypothesis** generates hundreds of inputs for you:
```python
@given(st.lists(st.floats(0, 100), min_size=4, max_size=4))
def test_iou_bounds(b): ...
```
It finds edge cases you didn't think of (zero-area boxes, inverted coordinates) and shrinks failures to the smallest example.

Keep slow tests (real model, GPU) marked and run them in a nightly or pre-release job.
""",
            ["Test shapes, dtypes, invariants and NaNs", "Golden tests catch drift after refactors and exports", "Inject dependencies so fakes are easy; mock external services", "Hypothesis generates edge cases and shrinks failures"],
            [res("Hypothesis documentation", "https://hypothesis.readthedocs.io/en/latest/", "docs"), res("Python docs: unittest.mock", "https://docs.python.org/3/library/unittest.mock.html", "docs")],
            """
Add to yesterday's test suite: a Hypothesis test that IoU is symmetric and within [0, 1] for random valid boxes; an NMS test that output count ≤ input count and no two kept boxes overlap above the threshold; and a test of a `run_inference(client, paths)` function where the HTTP client is a fake that returns canned responses. Fix any bug Hypothesis finds.
""",
            [
                q("Which is the best test for a detector's post-processing after an ONNX export?", ["Check the file size", "Golden test: compare outputs on reference images within a tolerance", "Check it imports", "Count layers"], 1, "Golden outputs catch silent numerical or preprocessing drift."),
                q("What does Hypothesis do when it finds a failing input?", ["Stops immediately with the raw input", "Shrinks it to a minimal failing example", "Ignores it", "Retries with the same input"], 1, "Shrinking makes failures easy to understand."),
                q("Easiest way to make code that calls a model easy to test?", ["Global model variable", "Inject a predictor object that tests can replace with a fake", "Load the model inside every function", "Use print statements"], 1, "Dependency injection makes fakes trivial."),
            ],
            [card("Five things to test in ML code", "Shapes/dtypes, invariants, pre/post-processing parity, overfit-a-batch smoke test, golden outputs within tolerance."), card("mock.patch vs dependency injection", "patch replaces names at runtime; injection passes the dependency in, which is cleaner and needs no patching."), card("Property-based testing", "Generate many random inputs that satisfy a strategy and check a property always holds; failures are shrunk.")],
        ),
        lesson(
            "Packaging: pyproject.toml, src layout and entry points",
            ["Structure a project with a src layout", "Write a pyproject.toml with dependencies and a CLI entry point", "Build and install a wheel"],
            """
A modern Python package:
```
platekit/
  pyproject.toml
  src/platekit/__init__.py
  src/platekit/boxes.py
  src/platekit/cli.py
  tests/
```
The **src layout** stops tests from accidentally importing the local folder instead of the installed package, so you test what users get.

`pyproject.toml` is the single config file:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "platekit"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["numpy>=1.24"]

[project.optional-dependencies]
dev = ["pytest", "mypy", "ruff"]

[project.scripts]
platekit = "platekit.cli:main"
```
- `[project.scripts]` creates a command-line tool on install.
- Optional dependency groups keep heavy extras (onnxruntime, torch) out of the core.
- Install while developing with `pip install -e ".[dev]"` (editable).
- Build with `python -m build` (or `uv build`), producing a **wheel** (.whl, ready to install) and an sdist.

Dependencies: libraries declare **ranges** (`numpy>=1.24`); applications and services **pin exact versions** with a lock file (`uv lock`, pip-tools) for reproducible builds. **uv** is a fast tool that manages environments, installs and locks.

Version with semantic versioning: MAJOR.MINOR.PATCH.
""",
            ["src layout so tests use the installed package", "pyproject.toml holds metadata, dependencies, scripts", "Libraries use ranges; services pin with a lock file", "pip install -e '.[dev]' while developing"],
            [res("Python Packaging User Guide: Packaging Python projects", "https://packaging.python.org/en/latest/tutorials/packaging-projects/", "docs"), res("Python Packaging User Guide: Writing pyproject.toml", "https://packaging.python.org/en/latest/guides/writing-pyproject-toml/", "docs")],
            """
Turn your IoU, NMS and AP functions plus tests into a `platekit` package with a src layout and the pyproject above. Add a CLI `platekit eval --pred preds.json --gt gt.json` that prints precision, recall and mAP50. Install it editable in a fresh venv, run the CLI, then build a wheel and install that in another fresh venv to prove it works.
""",
            [
                q("Why use a src layout?", ["It's faster", "Tests import the installed package rather than the raw folder", "It's required by pip", "It hides code"], 1, "It catches packaging mistakes like missing files."),
                q("Where do you declare a console command for your package?", ["setup.cfg only", "[project.scripts] in pyproject.toml", "__main__.py only", "requirements.txt"], 1, "Entry points under [project.scripts] create executables on install."),
                q("A production API service should specify dependencies how?", ["Unpinned names", "Exact pins via a lock file", "Only major versions", "Latest from GitHub"], 1, "Locks make builds reproducible."),
            ],
            [card("Editable install command", "pip install -e '.[dev]' (or uv pip install -e)."), card("Wheel vs sdist", "Wheel: built, ready-to-install archive. sdist: source archive that must be built."), card("Library vs application dependency pinning", "Library: compatible ranges. Application: exact pins in a lock file.")],
        ),
        lesson(
            "Code quality: ruff, mypy, pre-commit, logging and config",
            ["Set up linting, formatting and type checks", "Use logging instead of print", "Load configuration safely with environment variables"],
            """
**Lint and format**: **ruff** does both, very fast (replaces flake8, isort and black for most teams). `ruff check --fix` and `ruff format`. Configure in `pyproject.toml` under `[tool.ruff]`.

**Type check**: mypy in CI, as in Week 5.

**pre-commit** runs these on each `git commit` via `.pre-commit-config.yaml`, so bad code never reaches review. CI runs the same checks again.

**Logging** instead of print:
```python
import logging
log = logging.getLogger(__name__)
log.info("loaded model %s in %.2fs", path, dt)
```
Levels: DEBUG, INFO, WARNING, ERROR, CRITICAL. Configure handlers once at the entry point, not in libraries. Use lazy `%s` formatting, `log.exception()` inside `except` to include the traceback, and **structured JSON logs** in services so tools can search fields like `request_id` and `latency_ms`. Never log secrets or personal data such as full plate numbers linked to people without a reason.

**Configuration**: keep settings out of code. Environment variables for deployment values and secrets (12-factor style), and a typed settings object to read them, e.g. **pydantic-settings**:
```python
class Settings(BaseSettings):
    model_path: str
    conf_threshold: float = 0.5
```
Fail fast at startup if config is invalid.

**Errors**: raise specific exceptions, catch narrowly, never a bare `except:`.
""",
            ["ruff for lint + format; mypy for types", "pre-commit locally, same checks in CI", "logging with levels, configured once at the entry point", "Config from env vars via a typed settings object"],
            [res("Ruff documentation", "https://docs.astral.sh/ruff/", "docs"), res("Python docs: Logging HOWTO", "https://docs.python.org/3/howto/logging.html", "docs")],
            """
Add ruff, mypy and pytest to `platekit` via pre-commit. Replace every print in your CLI with logging, add a `--verbose` flag that switches to DEBUG, and read the default confidence threshold from a pydantic-settings class with an env var override. Make a commit and watch the hooks run.
""",
            [
                q("Where should a library configure logging handlers?", ["In every module", "Nowhere; the application's entry point configures them", "In __init__.py with basicConfig", "In tests only"], 1, "Libraries create loggers; applications decide where logs go."),
                q("Inside an except block, which call logs the traceback?", ["log.info", "log.exception", "print", "log.debug only"], 1, "log.exception logs at ERROR with the traceback."),
                q("Where should an API key for a model service live?", ["Hard-coded in the source", "In an environment variable or secret manager", "In the README", "In the logs"], 1, "Keep secrets out of code and version control."),
            ],
            [card("What does pre-commit do?", "Runs configured checks (ruff, mypy, tests) automatically on each git commit."), card("Why lazy %s formatting in logging?", "The string is only built if the level is enabled."), card("12-factor config rule", "Store config that varies by deployment in environment variables, not in code.")],
        ),
        lesson(
            "Performance: profiling, vectorization, memory and caching",
            ["Profile before optimising", "Replace Python loops with vectorised NumPy", "Reduce memory and cache repeated work"],
            """
**Measure first.** Guessing where time goes is usually wrong.
- `time.perf_counter()` or `timeit` for small pieces.
- **cProfile** for the whole program: `python -m cProfile -o out.prof script.py`, then view with `snakeviz` or `pstats` sorted by cumulative time.
- **py-spy** samples a running process with no code changes, great for production.
- **line_profiler** for line-by-line timing of one hot function.
- `torch.profiler` and `torch.cuda.synchronize()` before timing GPU code (CUDA calls are asynchronous).

**Typical wins, in order**
1. Better algorithm or data structure: a set lookup instead of a list scan (O(1) vs O(n)), the same ideas as your daily DSA practice.
2. **Vectorise**: one NumPy expression over arrays instead of a Python loop. Broadcasting computes all N×M IoUs at once, often 50 to 100× faster.
3. Avoid repeated work: `functools.lru_cache`, load the model once, precompute.
4. Batch I/O and inference calls.
5. Only then: Numba, Cython, or moving the hot loop to C++.

**Memory**: generators instead of lists for streams, `float32` instead of `float64`, `del` and `gc` for big temporaries, NumPy views vs copies (slicing returns a view; fancy indexing returns a copy), `tracemalloc` to find growth.
""",
            ["Profile first: cProfile, py-spy, line_profiler", "Algorithm and data structure before micro-tuning", "Vectorise with NumPy broadcasting", "Synchronize before timing GPU code"],
            [res("Python docs: The Python profilers", "https://docs.python.org/3/library/profile.html", "docs"), res("NumPy: Broadcasting", "https://numpy.org/doc/stable/user/basics.broadcasting.html", "docs")],
            """
Write a slow pure-Python pairwise IoU for 2,000 × 2,000 boxes with nested loops. Profile it with cProfile, then write a vectorised NumPy version using broadcasting and check both agree with `np.allclose`. Report the speed-up. Then use `tracemalloc` to compare peak memory for float64 vs float32 inputs.
""",
            [
                q("You want to see where a running production worker spends time without restarting it. Tool?", ["cProfile", "py-spy", "pytest", "mypy"], 1, "py-spy attaches to a running process and samples it."),
                q("Why call torch.cuda.synchronize() before stopping a timer?", ["To free memory", "CUDA kernels run asynchronously, so the timer could stop before work finishes", "To reset the GPU", "It's needed for gradients"], 1, "Without syncing you measure launch time, not compute time."),
                q("Checking `x in my_list` inside a loop over 100k items is slow. Simplest fix?", ["Use a set for membership", "Use threads", "Use a bigger machine", "Sort the list each time"], 0, "Set membership is O(1) on average."),
            ],
            [card("Order of performance fixes", "Measure, then algorithm/data structure, vectorise, avoid repeated work and batch, then compiled extensions."), card("NumPy view vs copy", "Basic slicing returns a view (shares memory); fancy/boolean indexing returns a copy."), card("Tools: cProfile vs py-spy vs line_profiler", "cProfile: function-level, in-process. py-spy: sampling, attach to running process. line_profiler: per-line timing of chosen functions.")],
        ),
        mock(
            "Interview practice: Python engineering mock",
            "Engineering-quality questions: how you test, package and speed up code. Use platekit as your example.",
            [
                "How do you test ML code when outputs aren't exact?",
                "Explain pytest fixtures and parametrize with an example.",
                "How do you structure and package a Python project for others to install?",
                "Your data pipeline is slow. Walk me through how you'd speed it up.",
                "How would you handle configuration and secrets in a Python service?",
                "What is mocking and when should you avoid it?",
            ],
            [
                card("Q: Testing ML code?", "Test invariants and contracts: shapes, dtypes, value ranges, no NaNs, symmetry/bounds of metrics, pre/post-processing parity, overfit-a-batch smoke test, golden outputs within tolerance, fixed seeds for determinism."),
                card("Q: Fixtures and parametrize?", "Fixtures provide reusable setup injected by argument name (scoped, with yield teardown). parametrize runs one test over many input/expected cases, e.g. IoU for identical, disjoint and overlapping boxes."),
                card("Q: Packaging?", "src layout, pyproject.toml with metadata, dependency ranges, optional extras and [project.scripts] entry point; tests in tests/; ruff/mypy/pytest in pre-commit and CI; build a wheel; lock dependencies for services."),
                card("Q: Slow pipeline?", "Profile (cProfile/py-spy) to find the hot spot; fix the algorithm or data structure; vectorise with NumPy; batch I/O and inference; parallelise I/O with threads/asyncio and CPU with processes; cache repeated work."),
                card("Q: Config and secrets?", "Env vars (or a secret manager) read into a typed settings object at startup, validated, fail fast; never commit secrets or log them."),
                card("Q: Mocking?", "Replacing a dependency with a fake to isolate the unit (HTTP, cloud, slow model). Avoid over-mocking internals, which couples tests to implementation; prefer dependency injection and real lightweight fakes."),
            ],
            [
                q("Where do shared pytest fixtures go?", ["setup.py", "conftest.py", "__init__.py", "pyproject.toml"], 1, "conftest.py makes fixtures available to tests below it."),
                q("Fastest way to compute all pairwise IoUs between two box arrays in Python?", ["Nested for loops", "NumPy broadcasting", "A dict of dicts", "Threads"], 1, "Vectorised array maths runs in C."),
                q("Which tool replaces flake8, isort and black for most teams?", ["mypy", "ruff", "pytest", "uv"], 1, "ruff lints and formats."),
            ],
            [res("pytest documentation", "https://docs.pytest.org/en/stable/", "docs")],
        ),
    ],
    "project": {
        "title": "platekit: a tested, packaged detection toolkit with CI",
        "brief": "Package the detection utilities you've written (IoU, NMS, AP, letterbox resize, plate crop) as an installable library with tests, types, a CLI and GitHub Actions CI. It shows engineering maturity beyond notebooks.",
        "steps": [
            "Organise code in a src layout with pyproject.toml, optional extras for onnxruntime, and a `platekit` CLI.",
            "Reach good test coverage with pytest: parametrized cases, a Hypothesis property test, a golden test on a reference image's boxes.",
            "Add ruff, mypy --strict and pytest to pre-commit.",
            "Write a GitHub Actions workflow that runs lint, type check and tests on Python 3.10 to 3.12.",
            "Profile and vectorise the slowest function; record the before and after timings in the README.",
            "Tag v0.1.0, build the wheel, and record a 2-minute explanation of how the project is structured.",
        ],
    },
}
