"""pre-commit, logging with --verbose, and pydantic-settings

Approach:
`.pre-commit-config.yaml`:
```
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0          # pin to the version you use
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
        additional_dependencies: [numpy, pydantic-settings]
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest -q
        language: system
        pass_filenames: false
```
Then `pip install pre-commit && pre-commit install`; every `git commit` runs the hooks on the staged files and blocks the commit if any fails (ruff's `--fix` edits files, so you re-add them and commit again).
Logging: each module uses `log = logging.getLogger(__name__)`; only the entry point configures handlers. `--verbose` switches the level from INFO to DEBUG, so debug lines (per-image details) appear only when asked. Config: a `BaseSettings` class reads defaults from code, overridden by environment variables with a prefix (`PLATEKIT_CONF_THRESHOLD=0.4`), and validates the type and range. The demo below shows the default, then an env override, then that a bad value fails loudly at start-up instead of halfway through a run. Logs go to stdout here only so the demo output is visible in one stream; a real CLI logs to stderr.

Expected output:
--- default, not verbose
INFO platekit.cli: conf threshold 0.50, IoU threshold 0.50
INFO platekit.cli: evaluated 2 images
--- --verbose with PLATEKIT_CONF_THRESHOLD=0.35
INFO platekit.cli: conf threshold 0.35, IoU threshold 0.50
DEBUG platekit.cli: img1.jpg: 3 detections above threshold
DEBUG platekit.cli: img2.jpg: 0 detections above threshold
INFO platekit.cli: evaluated 2 images
--- PLATEKIT_CONF_THRESHOLD=1.7
config error: Input should be less than or equal to 1
"""
import logging
import os
import sys

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger("platekit.cli")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PLATEKIT_")
    conf_threshold: float = Field(default=0.5, ge=0, le=1)
    iou_threshold: float = Field(default=0.5, ge=0, le=1)


def setup_logging(verbose: bool) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO, stream=sys.stdout,
                        format="%(levelname)s %(name)s: %(message)s", force=True)


def run(verbose: bool) -> None:
    setup_logging(verbose)
    s = Settings()
    log.info("conf threshold %.2f, IoU threshold %.2f", s.conf_threshold, s.iou_threshold)
    for image, n in (("img1.jpg", 3), ("img2.jpg", 0)):
        log.debug("%s: %d detections above threshold", image, n)
    log.info("evaluated 2 images")


print("--- default, not verbose")
run(verbose=False)
print("--- --verbose with PLATEKIT_CONF_THRESHOLD=0.35")
os.environ["PLATEKIT_CONF_THRESHOLD"] = "0.35"
run(verbose=True)
print("--- PLATEKIT_CONF_THRESHOLD=1.7")
os.environ["PLATEKIT_CONF_THRESHOLD"] = "1.7"
try:
    Settings()
except ValidationError as e:
    print("config error:", e.errors()[0]["msg"])
