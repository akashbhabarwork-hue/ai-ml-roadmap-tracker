// Code lab runner. Code runs in a Web Worker, away from the page, so a long loop never freezes the app
// and Stop can end it at once.
//
// Python uses Pyodide (CPython compiled to WebAssembly), loaded from the jsDelivr CDN the first time you
// run Python. numpy, pandas, scikit-learn, matplotlib and scipy load on demand from the same place.
// JavaScript runs in a plain worker.
//
// pyRunCore and jsRunCore are self-contained (no outside names), because their source text is what
// the worker runs. The Node tests call them directly.
export const PYODIDE_VERSION = "314.0.8";
export const PYODIDE_INDEX = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
export const PY_PACKAGES = ["numpy", "pandas", "scikit-learn", "matplotlib", "scipy"];

/** Runs one Python program in a ready Pyodide. post({type: "out"|"err"|"status"|"figure", ...}). */
export async function pyRunCore(py, msg, post) {
  const code = String(msg.code || "");
  const lines = String(msg.stdin || "").split("\n");
  if (lines.length && lines[lines.length - 1] === "") lines.pop();
  py.setStdout({ batched: (s) => post({ type: "out", text: `${s}\n` }) });
  py.setStderr({ batched: (s) => post({ type: "err", text: `${s}\n` }) });
  py.setStdin({ stdin: () => (lines.length ? lines.shift() : undefined) });
  let loadFailed = false;
  try {
    await py.loadPackagesFromImports(code, {
      messageCallback: (m) => { if (/^Loading /.test(m)) post({ type: "status", text: m }); },
      errorCallback: () => { loadFailed = true; },
    });
  } catch { loadFailed = true; }
  if (loadFailed) post({ type: "status", text: "Some packages couldn't be downloaded. Check your connection and run again." });
  const globals = py.globals.get("dict")();
  globals.set("__name__", "__main__");
  let ok = true;
  try {
    py.runPython("import os, warnings\nos.environ.setdefault('MPLBACKEND', 'AGG')\nwarnings.filterwarnings('ignore', message='.*non-interactive.*')");
    await py.runPythonAsync(code, { globals, filename: "main.py" });
  } catch (e) {
    ok = false;
    const text = String(e.message || e);
    const all = text.split("\n");
    const start = all.findIndex((l) => l.includes('File "main.py"'));
    let tidy = start >= 0 ? ["Traceback (most recent call last):", ...all.slice(start)].join("\n") : text;
    const missing = tidy.match(/No module named '([\w.]+)'/);
    if (missing && /included in the Pyodide distribution/.test(tidy)) {
      tidy = tidy.split("\n").filter((l) => !/^(The module .* is included|You can install it|  await |See https:\/\/pyodide)/.test(l)).join("\n").trimEnd();
      tidy += `\n\n${missing[1].split(".")[0]} is available, but it couldn't be downloaded. Check your connection and run again.`;
    } else if (missing) {
      tidy = tidy.trimEnd();
      const name = missing[1].split(".")[0];
      tidy += name === "torch" || name === "tensorflow"
        ? `\n\n${name} can't run in a browser. Use numpy or scikit-learn here, and run ${name} code on your computer or in Google Colab.`
        : `\n\nPure-Python packages can be added first with:\nimport micropip\nawait micropip.install("${name}")`;
    }
    post({ type: "err", text: `${tidy.trimEnd()}\n` });
  }
  // Figures made with matplotlib come back as PNG images.
  try {
    const figs = py.runPython(`
def _rt_figs():
    import sys
    if "matplotlib.pyplot" not in sys.modules:
        return []
    import io, base64, warnings
    import matplotlib.pyplot as plt
    out = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for n in plt.get_fignums():
            buf = io.BytesIO()
            plt.figure(n).savefig(buf, format="png", dpi=110, bbox_inches="tight")
            out.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out
_rt_figs()`);
    const list = figs && typeof figs.toJs === "function" ? figs.toJs() : figs || [];
    if (figs && typeof figs.destroy === "function") figs.destroy();
    for (const b64 of list) post({ type: "figure", png: b64 });
  } catch { /* figures are a bonus; the output is already shown */ }
  globals.destroy?.();
  return ok;
}

/** Runs one JavaScript program. console output and input() lines go through post. */
export async function jsRunCore(msg, post) {
  const lines = String(msg.stdin || "").split("\n");
  if (lines.length && lines[lines.length - 1] === "") lines.pop();
  const show = (v) => {
    if (typeof v === "string") return v;
    if (v instanceof Error) return v.stack || String(v);
    try { return typeof v === "object" && v !== null ? JSON.stringify(v, null, 2) : String(v); } catch { return String(v); }
  };
  const out = (type) => (...a) => post({ type, text: `${a.map(show).join(" ")}\n` });
  const con = { log: out("out"), info: out("out"), debug: out("out"), table: out("out"), warn: out("err"), error: out("err") };
  const input = (prompt = "") => { if (prompt) post({ type: "out", text: String(prompt) }); return lines.length ? lines.shift() : null; };
  const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
  try {
    const fn = new AsyncFunction("console", "input", String(msg.code || ""));
    await fn(con, input);
    return true;
  } catch (e) {
    // The program sits two lines into the function the runner makes, so line numbers are shifted back by 2.
    const at = String((e && e.stack) || "").match(/<anonymous>:(\d+):(\d+)/);
    const where = at ? ` (line ${Math.max(1, Number(at[1]) - 2)})` : "";
    post({ type: "err", text: `${e && e.name ? `${e.name}: ${e.message}` : String(e)}${where}\n` });
    return false;
  }
}

// ----- workers (browser only) -----
function pyWorkerSource() {
  return `const pyRunCore = ${pyRunCore.toString()};
let ready = null;
self.onmessage = async (e) => {
  const msg = e.data;
  const post = (m) => self.postMessage({ ...m, id: msg.id });
  try {
    if (!ready) {
      post({ type: "status", text: "Starting Python (the first run downloads about 10 MB)…" });
      ready = import(${JSON.stringify(PYODIDE_INDEX)} + "pyodide.mjs").then(({ loadPyodide }) => loadPyodide({ indexURL: ${JSON.stringify(PYODIDE_INDEX)} }));
    }
    const py = await ready;
    if (msg.warm) return post({ type: "done", ok: true });
    post({ type: "status", text: "" });
    const ok = await pyRunCore(py, msg, post);
    post({ type: "done", ok });
  } catch (err) {
    ready = null;
    post({ type: "err", text: "Python couldn't start: " + (err && err.message || err) + "\\nIt needs an internet connection the first time.\\n" });
    post({ type: "done", ok: false, failed: true });
  }
};`;
}
function jsWorkerSource() {
  return `const jsRunCore = ${jsRunCore.toString()};
self.onmessage = async (e) => {
  const msg = e.data;
  const post = (m) => self.postMessage({ ...m, id: msg.id });
  const ok = await jsRunCore(msg, post);
  post({ type: "done", ok });
};`;
}

const workers = {};
let seq = 0;
function workerFor(lang) {
  if (workers[lang]) return workers[lang];
  const src = lang === "python" ? pyWorkerSource() : jsWorkerSource();
  const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
  const w = new Worker(url, { type: lang === "python" ? "module" : "classic", name: `codelab-${lang}` });
  workers[lang] = { w, url, busy: null };
  return workers[lang];
}
export const pythonReady = () => !!workers.python;

/**
 * Runs code and streams what it prints. Returns a promise that settles when the program ends.
 * onEvent gets {type: "out"|"err"|"status"|"figure", text?, png?}.
 */
export function runCode(lang, code, stdin, onEvent) {
  const slot = workerFor(lang);
  if (slot.busy) stopCode(lang);
  const s = workerFor(lang);
  const id = ++seq;
  return new Promise((resolve) => {
    s.busy = { id, resolve };
    s.w.onmessage = (e) => {
      const m = e.data;
      if (m.id !== id) return;
      if (m.type === "done") { s.busy = null; resolve({ ok: m.ok, failed: !!m.failed }); if (m.failed) stopCode(lang, true); return; }
      onEvent(m);
    };
    s.w.onerror = (e) => { onEvent({ type: "err", text: `${e.message || "The runner stopped."}\n` }); s.busy = null; resolve({ ok: false }); stopCode(lang, true); };
    s.w.postMessage({ id, code, stdin });
  });
}
/** Ends a running program. Python has to start again next time (a few seconds once cached). */
export function stopCode(lang, quiet = false) {
  const s = workers[lang];
  if (!s) return;
  s.w.terminate();
  URL.revokeObjectURL(s.url);
  if (s.busy && !quiet) s.busy.resolve({ ok: false, stopped: true });
  delete workers[lang];
}
/** Starts Python in the background so the first Run is quicker. */
export function warmPython() {
  if (workers.python) return;
  const s = workerFor("python");
  s.w.postMessage({ id: ++seq, warm: true });
}
