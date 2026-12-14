"""Runs every worked solution and reports failures.

DSA files carry their own asserts and must print "all tests passed".
ML files must run without error; their "Expected output" section is compared with what they print.
ML files that contain SKIP_MARKER need downloads or hardware this check can't assume; they are only compiled.
Config is set in the variables below.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
DSA_DIR = HERE / "solutions" / "dsa"
ML_DIR = HERE / "solutions" / "ml"
TIMEOUT_S = 600
ONLY = sys.argv[1:]  # optional file stems to run, e.g. m1l1 two-sum
COMPARE_ML_OUTPUT = True
SKIP_MARKER = "# verify: skip"


def expected_output(text: str) -> str:
    doc = text.split('"""')[1]
    if "Expected output:" not in doc:
        return ""
    return doc.split("Expected output:", 1)[1].strip()


def run(path: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, path.name], cwd=path.parent, capture_output=True, text=True, timeout=TIMEOUT_S)


def main() -> int:
    failures = []
    files = sorted(DSA_DIR.glob("*.py")) + sorted(ML_DIR.glob("*.py"))
    if ONLY:
        files = [f for f in files if f.stem in ONLY]
    skipped = []
    for f in files:
        if f.parent == ML_DIR and SKIP_MARKER in f.read_text():
            c = subprocess.run([sys.executable, "-m", "py_compile", str(f)], capture_output=True, text=True)
            if c.returncode != 0:
                failures.append((f.name, "does not compile"))
            skipped.append(f.name)
            continue
        try:
            r = run(f)
        except subprocess.TimeoutExpired:
            failures.append((f.name, "timed out"))
            continue
        if r.returncode != 0:
            failures.append((f.name, (r.stderr or r.stdout).strip().splitlines()[-1:]))
        elif f.parent == DSA_DIR and "all tests passed" not in r.stdout:
            failures.append((f.name, "did not print 'all tests passed'"))
        elif f.parent == ML_DIR and COMPARE_ML_OUTPUT:
            want = expected_output(f.read_text())
            if want and want != r.stdout.strip():
                failures.append((f.name, f"output differs:\n--- expected\n{want}\n--- got\n{r.stdout.strip()}"))
    print(f"{len(files) - len(failures)}/{len(files)} solutions ok")
    if skipped:
        print(f"compiled only, not run ({SKIP_MARKER}): {', '.join(skipped)}")
    for name, why in failures:
        print(f"FAIL {name}: {why}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
