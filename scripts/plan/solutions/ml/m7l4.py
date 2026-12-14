"""Containerising plate-service and shrinking the image

Approach:
A multi-stage Dockerfile: the first stage has the build tools and installs the wheels; the final stage copies only the installed packages and the app, so compilers and caches never reach production.
```
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home app
WORKDIR /app
COPY --from=build /install /usr/local
COPY app/ app/
COPY models/plate.onnx models/plate.onnx
USER app
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```
`.dockerignore` (keeps the build context small and secrets out of the image):
```
.git
.venv
__pycache__/
*.pyc
data/
mlruns/
notebooks/
tests/
.env
```
Steps: `docker build -t plate-service:0.1 .`, `docker images plate-service` for the size, `docker run -p 8000:8000 plate-service:0.1`, then `curl -F image=@car.jpg localhost:8000/detect`. Measure cold start as the time from `docker run` until `/ready` returns 200 (a small shell loop with `curl` and `date +%s.%N`).
What usually shrinks the image most: install `onnxruntime` instead of full `torch` (PyTorch alone is over 700 MB on CPU and several GB with CUDA), use `opencv-python-headless` instead of `opencv-python`, and use `-slim` rather than the full Python base. A typical result is going from about 2.5 GB to around 400 MB. Record your own before and after: the numbers depend on your requirements. requirements.txt for the slim service: `fastapi`, `uvicorn[standard]`, `python-multipart`, `onnxruntime`, `numpy`, `pillow`.
"""
