// Node tests for the parts that don't need a phone: backup and restore, and the Drive sync merge.
// Run with: npm test
// The real src/ modules are bundled with esbuild, with IndexedDB and Capacitor swapped for in-memory stand-ins.
import { build } from "esbuild";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const swap = {
  name: "swap",
  setup(b) {
    b.onResolve({ filter: /^\.\/db\.js$/ }, () => ({ path: join(here, "mock-db.js") }));
    b.onResolve({ filter: /^@capacitor\// }, () => ({ path: join(here, "mock-capacitor.js") }));
  },
};

// FileReader exists in browsers, not in Node.
globalThis.FileReader = class {
  readAsDataURL(blob) {
    blob.arrayBuffer().then((buf) => {
      this.result = `data:${blob.type || "application/octet-stream"};base64,${Buffer.from(buf).toString("base64")}`;
      this.onload?.();
    }, (e) => { this.error = e; this.onerror?.(); });
  }
};

const dir = await mkdtemp(join(tmpdir(), "rt-test-"));
let failed = 0;
let passed = 0;
const check = (name, ok, detail = "") => { if (ok) { passed++; console.log(`  ok   ${name}`); } else { failed++; console.log(`  FAIL ${name} ${detail}`); } };
try {
  const out = join(dir, "bundle.mjs");
  await build({ entryPoints: [join(here, "entry.js")], bundle: true, format: "esm", platform: "neutral", outfile: out, plugins: [swap], logLevel: "error" });
  const mod = await import(pathToFileURL(out).href);
  for (const [group, tests] of Object.entries(mod.suites)) {
    console.log(group);
    for (const [name, fn] of Object.entries(tests)) {
      try { await fn(check); } catch (e) { check(name, false, `threw: ${e.stack || e}`); }
    }
  }
} finally {
  await rm(dir, { recursive: true, force: true });
}
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
