// Builds the plan that ships inside the app (www/plans/ai-ml-12-week.json) from:
//   scripts/plan/ai-ml-12-week-plan.json   the 12-week plan (learnplan/v1)
//   scripts/plan/solutions/ml/m<M>l<L>.py   worked solution for a lesson's ML exercise
//   scripts/plan/solutions/dsa/<slug>.py    worked solution for a LeetCode problem
// Each solution file starts with a docstring:
//   """Title line
//
//   Approach:
//   ...
//
//   Complexity:          (optional)
//   ...
//
//   Expected output:     (optional)
//   ...
//   """
// and the rest of the file is the code shown in the app.
// Run: node scripts/plan/build-plan.mjs   (npm run plan)
import { readFileSync, writeFileSync, readdirSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { validatePlan } from "../../src/plan-schema.js";

// ---- config ----
const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, "..", "..");
const SOURCE = join(HERE, "ai-ml-12-week-plan.json");
const ML_DIR = join(HERE, "solutions", "ml");
const DSA_DIR = join(HERE, "solutions", "dsa");
const OUT = join(ROOT, "www", "plans", "ai-ml-12-week.json");
const BUILTIN_ID = "ai-ml-12w";
const VERSION = 1; // bump when the shipped content changes, so phones upgrade their copy
const START_DATE = "2026-12-14";
const START_YEAR = 2026;
const MONTHS = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };

export function parseSolutionFile(text) {
  const m = text.match(/^\s*(?:"""|''')([\s\S]*?)(?:"""|''')\s*\n?([\s\S]*)$/);
  if (!m) throw new Error("solution file must start with a docstring");
  const doc = m[1].replace(/\r\n/g, "\n");
  const code = m[2].replace(/\r\n/g, "\n").replace(/^\s*\n/, "").replace(/\s+$/, "");
  const lines = doc.split("\n");
  const title = lines.shift().trim();
  const sections = {};
  let key = null;
  for (const line of lines) {
    const h = line.match(/^(Approach|Complexity|Expected output):\s*$/);
    if (h) { key = h[1]; sections[key] = []; continue; }
    if (key) sections[key].push(line);
  }
  const get = (k) => (sections[k] || []).join("\n").replace(/^\n+|\s+$/g, "");
  return { title, approach: get("Approach"), complexity: get("Complexity").replace(/\s*\n\s*/g, " "), output: get("Expected output"), code };
}

function lessonDate(title) {
  const m = title.match(/^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) ([A-Z][a-z]{2})\b/);
  if (!m) return "";
  const month = MONTHS[m[2]];
  const year = month >= 12 ? START_YEAR : START_YEAR + 1;
  return `${year}-${String(month).padStart(2, "0")}-${String(m[1]).padStart(2, "0")}`;
}

function dsaProblems(practice) {
  const out = [];
  for (const m of practice.matchAll(/^- (.+?): (https:\/\/leetcode\.com\/problems\/([a-z0-9-]+)\/)$/gm)) out.push({ title: m[1], url: m[2], slug: m[3] });
  return out;
}

export function buildPlan() {
  const plan = JSON.parse(readFileSync(SOURCE, "utf8"));
  const missing = { ml: [], dsa: [] };
  let mlCount = 0, dsaCount = 0;
  plan.modules.forEach((mod, mi) => {
    mod.lessons.forEach((lesson, li) => {
      const id = `m${mi + 1}l${li + 1}`;
      const date = lessonDate(lesson.title);
      if (date) lesson.date = date;
      const solutions = [];
      const mlFile = join(ML_DIR, `${id}.py`);
      if (existsSync(mlFile)) {
        solutions.push({ kind: "ml", ...parseSolutionFile(readFileSync(mlFile, "utf8")) });
        mlCount++;
      } else if (!/^Sun /.test(lesson.title)) missing.ml.push(id);
      for (const p of dsaProblems(lesson.practice || "")) {
        const f = join(DSA_DIR, `${p.slug}.py`);
        if (!existsSync(f)) { missing.dsa.push(p.slug); continue; }
        const s = parseSolutionFile(readFileSync(f, "utf8"));
        solutions.push({ kind: "dsa", ...s, title: p.title, url: p.url });
        dsaCount++;
      }
      lesson.solutions = solutions;
    });
  });
  plan.builtinId = BUILTIN_ID;
  plan.version = VERSION;
  plan.startDate = START_DATE;
  return { plan, missing, mlCount, dsaCount };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const { plan, missing, mlCount, dsaCount } = buildPlan();
  const { plan: checked, errors, warnings } = validatePlan(plan);
  if (!checked) { console.error("Plan failed validation:\n" + errors.join("\n")); process.exit(1); }
  const dropped = warnings.filter((w) => /solutions/.test(w));
  if (dropped.length) { console.error("Solutions dropped by the validator:\n" + dropped.join("\n")); process.exit(1); }
  writeFileSync(OUT, JSON.stringify(plan));
  const known = new Set(readdirSync(DSA_DIR).map((f) => f.replace(/\.py$/, "")));
  console.log(`Wrote ${OUT}: ${plan.modules.length} modules, ${mlCount} ML solutions, ${dsaCount} DSA solutions (${known.size} files).`);
  if (missing.ml.length) console.log(`No ML solution yet for: ${missing.ml.join(", ")}`);
  if (missing.dsa.length) console.log(`No DSA solution yet for: ${[...new Set(missing.dsa)].join(", ")}`);
}
