from helpers import q, card, res, yt, lesson, mock

WEEK = {
    "title": "Week 7: MLOps I, serve and ship the plate model",
    "summary": "Take your plate detector from weights file to a running, tested service: experiment tracking and versioning, ONNX export with parity checks, a FastAPI server, a Docker image and CI with an evaluation gate.",
    "lessons": [
        lesson(
            "The ML lifecycle, experiment tracking and versioning",
            ["Describe the stages of the ML lifecycle", "Track experiments with MLflow", "Version data and models so any result can be reproduced"],
            """
The **ML lifecycle**: define the problem and metric → collect and label data → train and evaluate → deploy → monitor → collect feedback and retrain. MLOps is the practice of making that loop **reproducible, automated and observable**.

**Reproducibility** means you can answer: *which code, data, config and environment produced this model?* You need:
- **Code**: a git commit hash.
- **Data**: a version, since datasets change as you add night images or fix labels. **DVC** stores data in remote storage (S3, GCS, Drive) and keeps small pointer files in git, so `git checkout` + `dvc pull` restores the exact dataset. Alternatives: lakeFS, or versioned folders with manifests and hashes.
- **Config and hyperparameters**: in files, not hard-coded.
- **Environment**: locked dependencies and a Docker image.
- **Seeds**, noting GPU non-determinism.

**Experiment tracking**: log params, metrics per epoch, artifacts (weights, plots, confusion matrices) and the git hash for every run, so you can compare runs instead of hunting through folders. **MLflow** is open source (`mlflow.log_param`, `log_metric`, `log_artifact`, autologging for many frameworks) and has a **model registry** with versions and stages or aliases (e.g. "staging", "production"). Weights & Biases is a popular hosted alternative. Ultralytics YOLO can log to both.

Interview line: "Every model in production can be traced back to a commit, a data version and a run with its metrics."
""",
            ["Lifecycle: problem, data, train, deploy, monitor, retrain", "Reproduce = code hash + data version + config + environment + seed", "DVC versions data with pointer files in git", "MLflow tracks runs and registers model versions"],
            [res("MLflow documentation", "https://mlflow.org/docs/latest/", "docs"), res("DVC: Get started", "https://dvc.org/doc/start", "docs")],
            """
Run `mlflow ui` locally. Re-train a small model (your Week 1 pipeline or a short YOLO fine-tune of a few epochs) three times with different settings, logging params, per-epoch metrics, the git commit and the final weights as an artifact. Compare runs in the UI and register the best one. Then put a small dataset folder under DVC with a local remote and practise `dvc add`, `git commit`, `dvc push` and `dvc pull`.
""",
            [
                q("What does DVC keep in git?", ["The full dataset", "Small pointer files that reference data in remote storage", "Only model weights", "Nothing"], 1, "Large files live in remote storage; git tracks their hashes."),
                q("Which is NOT needed to reproduce a training run?", ["Code commit", "Data version", "Config and seed", "The developer's IDE theme"], 3, "Everything else defines the result."),
                q("What does a model registry add over saving files in a folder?", ["Faster training", "Versioned models with metadata and stages/aliases like production", "Automatic labeling", "GPU scheduling"], 1, "It's a controlled catalogue of deployable models."),
            ],
            [card("What makes a training run reproducible?", "Code commit, data version, config/hyperparameters, locked environment, random seeds."), card("MLflow's main parts", "Tracking (params, metrics, artifacts), Models (packaging), Model Registry (versions and aliases)."), card("Why version data?", "Datasets change; without versions you can't explain or reproduce a model's behaviour or roll back.")],
        ),
        lesson(
            "Exporting models: PyTorch to ONNX with parity checks",
            ["Export a PyTorch or YOLO model to ONNX", "Handle dynamic shapes and opsets", "Verify numerical parity and run with ONNX Runtime"],
            """
**ONNX** is a portable graph format: export once, run on many runtimes (ONNX Runtime on CPU/GPU, TensorRT, OpenVINO, ONNX Runtime Mobile), without PyTorch at serving time.

```python
torch.onnx.export(model.eval(), dummy, "model.onnx", opset_version=17,
                  input_names=["images"], output_names=["out"],
                  dynamic_axes={"images": {0: "batch"}})
```
For Ultralytics: `yolo export model=best.pt format=onnx dynamic=True simplify=True` (other formats include `tflite`, `engine` for TensorRT, `openvino`).

Things that go wrong:
- **Python control flow** depending on data is frozen at export time (tracing records one path).
- **Unsupported ops** for the chosen opset; raise the opset or rewrite the op.
- **Dynamic shapes**: declare `dynamic_axes`, otherwise the batch size or image size is fixed.
- **Pre- and post-processing** (letterbox resize, normalisation, NMS) may or may not be inside the graph. Decide deliberately and keep one reference implementation.

**Always check parity**: run the same input through PyTorch and ONNX Runtime and compare with `np.testing.assert_allclose(torch_out, ort_out, rtol=1e-3, atol=1e-4)`, then compare **task metrics** (mAP on the val set), not just raw tensors. Run `onnx.checker.check_model` and look at the graph in **Netron**.

ONNX Runtime basics: `sess = ort.InferenceSession("model.onnx", providers=["CPUExecutionProvider"])`, `sess.run(None, {"images": x})`. Graph optimisations are on by default.
""",
            ["ONNX = portable graph, runs without PyTorch", "Set opset and dynamic_axes; tracing freezes control flow", "Decide where pre/post-processing and NMS live", "Check parity on tensors and on mAP"],
            [res("PyTorch: Exporting a model to ONNX", "https://pytorch.org/tutorials/beginner/onnx/export_simple_model_to_onnx_tutorial.html", "docs"), res("Ultralytics: Model export", "https://docs.ultralytics.com/modes/export/", "docs")],
            """
Export your plate model to ONNX with a dynamic batch axis. Open it in Netron and note the input and output shapes. Write `parity_check.py` that runs 20 validation images through PyTorch and ONNX Runtime, asserts closeness on raw outputs, and compares mAP50 after your shared post-processing. Time both on CPU at batch 1 and 8.
""",
            [
                q("Your exported model only accepts batch size 1. Likely cause?", ["Wrong opset", "No dynamic_axes declared for the batch dimension", "Model is in train mode", "ONNX can't batch"], 1, "Without dynamic axes, shapes are fixed to the dummy input."),
                q("Why can tracing-based export give wrong results for some models?", ["It quantizes weights", "Data-dependent Python control flow is recorded for one path only", "It removes layers", "It changes the optimizer"], 1, "Branches not taken during tracing disappear."),
                q("Best evidence that an export is correct?", ["The file loads", "Output tensors match within tolerance and val mAP matches", "The file is smaller", "Netron opens it"], 1, "Check both numerical and task-level parity."),
            ],
            [card("Why export to ONNX?", "Portable, framework-independent graph that runs on optimised runtimes (ORT, TensorRT, OpenVINO, mobile) without PyTorch."), card("Two parity checks after export", "Raw outputs close (assert_allclose) and task metric (mAP) unchanged on the val set."), card("What is Netron?", "A viewer for model graphs (ONNX, TFLite, etc.) to inspect ops, shapes and names.")],
        ),
        lesson(
            "Serving with FastAPI",
            ["Build an inference API with request validation", "Load the model once and handle images efficiently", "Add health checks and measure latency"],
            """
A minimal, production-minded service:
```python
app = FastAPI()
session: ort.InferenceSession | None = None

@asynccontextmanager
async def lifespan(app):
    global session
    session = ort.InferenceSession(settings.model_path)   # load ONCE
    yield

app = FastAPI(lifespan=lifespan)

@app.post("/detect", response_model=DetectResponse)
def detect(file: UploadFile, conf: float = 0.5):   # def -> runs in thread pool
    img = decode_and_letterbox(file.file.read())
    boxes = postprocess(session.run(None, {"images": img})[0], conf)
    return DetectResponse(boxes=boxes)
```
Key points:
- **Load the model once** at startup (lifespan), never per request.
- **pydantic** request and response models give validation and automatic OpenAPI docs at `/docs`.
- Inference is CPU-bound and blocking: use a plain `def` endpoint (FastAPI runs it in a thread pool) or `await asyncio.to_thread(...)`; never block an `async def` endpoint.
- **Health endpoints**: `/health` (liveness: process is up) and `/ready` (readiness: model loaded) for orchestrators.
- **Batching**: for GPU throughput, collect requests for a few milliseconds and run them as one batch (dynamic batching; Triton and Ray Serve do this for you).
- Run with **uvicorn** (or gunicorn with uvicorn workers); with several workers, each process holds its own model copy, so watch memory.
- Log request id, latency and model version; validate image size and type to reject bad inputs early.

Measure **p50, p95, p99 latency** and throughput with a load tool (locust, hey, or your Week 5 async client).
""",
            ["Load the model once at startup", "pydantic schemas for validation and docs", "Blocking inference in def endpoints or to_thread", "Health and readiness endpoints; measure p95/p99"],
            [res("FastAPI: Tutorial, user guide", "https://fastapi.tiangolo.com/tutorial/", "docs"), res("FastAPI: Lifespan events", "https://fastapi.tiangolo.com/advanced/events/", "docs")],
            """
Build `plate-service` with FastAPI: `/detect` (image upload → JSON boxes with scores), `/health`, `/ready` and `/version` (returns model version and git hash). Use your ONNX model and platekit post-processing. Write two pytest tests with `TestClient`. Then hammer it with your Week 5 async client and record p50 and p95 latency at concurrency 1, 4 and 16.
""",
            [
                q("Where should the model be loaded in a FastAPI app?", ["Inside each request handler", "Once at startup via lifespan", "In a background thread per request", "In the client"], 1, "Loading per request adds huge latency and memory churn."),
                q("Inference is a blocking CPU call. Which endpoint style is safe?", ["async def calling it directly", "def endpoint (run in thread pool) or async def with to_thread", "Either, no difference", "Only WebSockets"], 1, "A blocking call inside async def stalls the event loop."),
                q("Why report p95/p99 latency, not just the average?", ["They're easier to compute", "Tail latency is what slow users experience and what SLAs target", "Averages are always wrong", "Load balancers need them"], 1, "Averages hide slow outliers."),
            ],
            [card("Liveness vs readiness", "Liveness: process is alive (restart if not). Readiness: ready to serve, e.g. model loaded (don't route traffic until true)."), card("Why dynamic batching?", "Groups concurrent requests into one forward pass to raise GPU utilisation and throughput, at a small latency cost."), card("Multiple uvicorn workers and memory", "Each worker process loads its own model copy, so memory scales with workers.")],
        ),
        lesson(
            "Docker for ML services",
            ["Write a small, cacheable Dockerfile", "Use multi-stage builds and slim bases", "Know CPU vs GPU image differences"],
            """
A container packages code, dependencies and runtime so the service behaves the same on your laptop, CI and the server.

```dockerfile
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY src/ src/
COPY models/plate.onnx models/
RUN useradd -m app && chown -R app /app
USER app
EXPOSE 8000
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
```
Habits that matter:
- **Layer caching**: copy the dependency file and install *before* copying code, so code changes don't reinstall everything.
- **Slim bases** and `--no-cache-dir`; a `.dockerignore` to keep datasets, `.git` and notebooks out.
- **Multi-stage builds**: compile or build wheels in a big "builder" stage, copy only results into a small runtime stage.
- **Don't run as root**; pass config and secrets via environment variables at run time, never bake secrets into the image.
- **Model weights**: bake small models into the image for simplicity, or download a pinned version from a registry or bucket at startup for big ones.
- **GPU**: start from an NVIDIA CUDA runtime base (or a PyTorch CUDA image), run with `--gpus all` and the NVIDIA container toolkit. CUDA, driver and framework versions must match.
- Tag images with the git hash and model version, not only `latest`.
- Add a `HEALTHCHECK` or rely on the orchestrator's probes.
""",
            ["Install dependencies before copying code for layer caching", "Slim base, .dockerignore, multi-stage for small images", "Non-root user, secrets at runtime", "Tag with git hash and model version"],
            [res("Docker: Get started", "https://docs.docker.com/get-started/", "docs"), res("Docker: Multi-stage builds", "https://docs.docker.com/build/building/multi-stage/", "docs")],
            """
Containerise `plate-service` with the Dockerfile above (adapt paths). Build it, check the image size with `docker images`, run it, and call `/detect`. Then shrink it: add a `.dockerignore`, try a multi-stage build, and remove unneeded dependencies. Record the before and after size and the cold-start time.
""",
            [
                q("Why copy requirements and install them before copying source code?", ["Security", "So code changes don't invalidate the cached dependency layer", "Docker requires it", "To reduce CPU use"], 1, "Docker caches layers in order; unchanged early layers are reused."),
                q("Best way to give an API key to a container?", ["Bake it into the image", "Pass it as an environment variable or secret at runtime", "Put it in the Dockerfile", "Commit it to git"], 1, "Images are often shared and stored; secrets must not be inside."),
                q("What does a multi-stage build achieve?", ["Faster GPUs", "A smaller final image containing only runtime needs", "Automatic scaling", "Model quantization"], 1, "Build tools stay in the builder stage."),
            ],
            [card("Three ways to shrink an image", "Slim base, multi-stage build, .dockerignore and --no-cache-dir (and fewer dependencies)."), card("Why not run containers as root?", "Limits damage if the app is compromised."), card("Image tagging habit", "Tag with git commit hash and model version so you know exactly what is deployed.")],
        ),
        lesson(
            "CI/CD for ML with an evaluation gate",
            ["Build a GitHub Actions pipeline for an ML service", "Add a model evaluation gate before release", "Describe safe rollout strategies"],
            """
**CI (continuous integration)** on every push or pull request: lint, type check, unit tests, build the Docker image, run a smoke test against the container.

**ML-specific checks**:
- **Evaluation gate**: run the candidate model on a fixed, versioned validation set and **fail the pipeline** if key metrics drop (e.g. mAP50-95 below the production model minus 0.5 points, or recall at the chosen threshold below target), or if p95 latency on a reference machine rises above budget.
- **Data validation**: schema checks, label sanity, class balance (Great Expectations, pandera, or simple asserts).
- **Parity test** between training and exported model (Week 7 Tuesday).

**CD (continuous delivery/deployment)**: push the image to a registry, deploy to staging, then production. Safe rollouts:
- **Shadow** deployment: the new model gets a copy of real traffic but its answers aren't used; compare offline.
- **Canary**: send 5% of traffic to the new model, watch metrics, then ramp up.
- **Blue-green**: two full environments, switch traffic at once, instant rollback.
- **A/B test** when you need to measure a business metric.

Keep **rollback** one command away: the previous image tag and model version stay available.

GitHub Actions basics: a YAML file in `.github/workflows/` with `on:` triggers, `jobs:`, `runs-on:` and `steps:` that `uses:` actions (checkout, setup-python, docker build-push) or `run:` shell commands. Store credentials in repository **secrets**. Big evaluation runs can use a self-hosted or GPU runner, or run nightly instead of on every push.
""",
            ["CI: lint, types, tests, build image, smoke test", "Evaluation gate fails the build on metric or latency regressions", "Shadow, canary, blue-green, A/B rollouts", "Rollback must be one step"],
            [res("GitHub Actions documentation", "https://docs.github.com/en/actions", "docs"), res("Made With ML: MLOps course (free)", "https://madewithml.com/", "course")],
            """
Add `.github/workflows/ci.yml` to `plate-service`: install, ruff, mypy, pytest, docker build, start the container and curl `/health`. Add an `eval_gate.py` step that runs the model on a small committed validation subset and fails if mAP50 is below a threshold you set from today's number. Break the model on purpose (for example a wrong normalisation) and confirm CI fails.
""",
            [
                q("What is a canary release?", ["Testing on synthetic data", "Sending a small share of live traffic to the new version and watching metrics before ramping up", "Running two models offline", "Deploying at night"], 1, "It limits the blast radius of a bad model."),
                q("In shadow mode, the new model's predictions are:", ["Shown to users", "Computed on real traffic but not used for responses", "Discarded without logging", "Used for training only"], 1, "Shadowing compares behaviour safely."),
                q("What should an evaluation gate compare against?", ["Nothing, just run it", "A fixed versioned dataset and the current production model's metrics and latency budget", "Training loss", "Model size only"], 1, "Gates need a stable reference to catch regressions."),
            ],
            [card("ML checks to add to CI", "Unit tests, data validation, export parity, evaluation gate on a versioned set (metric and latency), container smoke test."), card("Shadow vs canary vs blue-green", "Shadow: new model sees traffic, answers unused. Canary: small % of real traffic. Blue-green: two full environments, switch and roll back instantly."), card("Where do CI credentials live in GitHub Actions?", "Repository or environment secrets, referenced as ${{ secrets.NAME }}.")],
        ),
        mock(
            "Interview practice: MLOps and deployment mock",
            "Deployment is your strength. Make the answers structured: say the steps in order and name the tools you'd use and why.",
            [
                "Walk me through taking a trained PyTorch detector to a production API.",
                "How do you make sure an exported ONNX or TFLite model behaves like the original?",
                "How do you make an ML training run reproducible?",
                "How would you roll out a new model version safely?",
                "Your API's p95 latency doubled after a deploy. How do you investigate?",
                "What goes into a Dockerfile for an ML service and what do you avoid?",
            ],
            [
                card("Q: PyTorch detector to production API?", "Freeze and version the model; export to ONNX with dynamic batch; parity check on tensors and mAP; serve with FastAPI (model loaded once, validation, health/ready); Docker image tagged with git hash and model version; CI with tests and eval gate; canary rollout; monitor latency, errors and drift."),
                card("Q: Export parity?", "Same preprocessing code or tests proving equivalence; compare raw outputs with assert_allclose on sample images; compare mAP on the val set; check per-slice metrics (small plates, night) after quantization."),
                card("Q: Reproducible run?", "Git commit, data version (DVC), config files, locked env/Docker image, seeds, logged in an experiment tracker (MLflow) with metrics and artifacts."),
                card("Q: Safe rollout?", "Offline eval gate, then shadow on live traffic, then canary at a few percent with metric/latency alarms, then ramp up; keep the previous version for one-step rollback."),
                card("Q: p95 doubled after deploy?", "Check what changed (model size, batch, threads, image, instance type); compare dashboards per version; profile a request; check CPU throttling, thread settings (ORT intra-op threads vs workers), cold starts and input sizes; roll back if user impact is high."),
                card("Q: ML Dockerfile?", "Slim pinned base, install locked deps before copying code (cache), copy code and model, non-root user, config/secrets via env at runtime, healthcheck, tag with hash. Avoid baking secrets, datasets, dev tools and latest tags."),
            ],
            [
                q("Which strategy allows the fastest full rollback?", ["Canary", "Blue-green", "Shadow", "Retraining"], 1, "The old environment stays live; switch traffic back."),
                q("Your ONNX model's mAP dropped 4 points vs PyTorch but tensors match on random inputs. Likely cause?", ["ONNX bug", "Different pre-processing (resize, letterbox, normalisation) in the serving path", "Too many layers", "Wrong opset"], 1, "Random tensors skip the real preprocessing; real images expose the mismatch."),
                q("Which belongs in experiment tracking?", ["Only final accuracy", "Params, per-epoch metrics, artifacts, git hash and data version", "Only the code", "Only the Docker tag"], 1, "Everything needed to compare and reproduce."),
            ],
            [res("Huyen Chip: ML interviews book, MLOps chapters", "https://huyenchip.com/ml-interviews-book/", "book")],
        ),
    ],
    "project": {
        "title": "plate-service: ONNX + FastAPI + Docker + CI",
        "brief": "Ship your plate detector as a real service with everything an interviewer would ask about: versioned model, export parity, API, container, CI with an evaluation gate, and latency numbers.",
        "steps": [
            "Register the current best plate model in MLflow with its data version and metrics.",
            "Export to ONNX, pass the parity script on tensors and mAP, and commit the report.",
            "Serve it with FastAPI (/detect, /health, /ready, /version), with pydantic schemas and TestClient tests.",
            "Write a slim Dockerfile (non-root, cached layers) and tag the image with the git hash and model version.",
            "Add GitHub Actions CI: lint, types, tests, docker build, container smoke test and the mAP evaluation gate.",
            "Load-test with your async client; publish a table of p50/p95 latency and throughput at different concurrency levels. Record a 2-minute walkthrough.",
        ],
    },
}
