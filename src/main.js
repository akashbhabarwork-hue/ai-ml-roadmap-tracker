import { marked } from "marked";
import { Capacitor } from "@capacitor/core";
import { Haptics, ImpactStyle, NotificationType } from "@capacitor/haptics";
import { LocalNotifications } from "@capacitor/local-notifications";
import { Browser } from "@capacitor/browser";
import roadmap from "./roadmap.json";
import quizBank from "./quiz.json";
import topicsP1 from "./topics/p1.json";
import topicsP2 from "./topics/p2.json";
import topicsP3 from "./topics/p3.json";
import * as db from "./db.js";
import { Recorder, extForMime } from "./recorder.js";
import { Share } from "@capacitor/share";
import { exportBackup, restoreBackup, shareBlob, shareFile } from "./backup.js";
import { PROVIDERS, complete, listModels, testConnection } from "./ai.js";
import { getKey, setKey, removeKey, maskKey } from "./secure.js";
import { LEVELS, validatePlan, buildPlanPrompt, parsePlanText, parseExtras, planStats, exportablePlan, lessonExplainPrompt, lessonQuizPrompt, lessonCardsPrompt } from "./plan-schema.js";
import { dueCards, grade, masteredCount } from "./srs.js";
import { safeMd, safeMdInline } from "./md.js";
import { scene, mascot, phaseScene } from "./illustrations.js";
import { processImage, rotateImage, makeThumb, sketchPad } from "./pages.js";
import { driveAvailable, driveIsWeb, preloadWebSignIn, DRIVE_FILE_LIMIT, syncNow, syncInteractive, connectDrive, disconnectDrive, syncState, syncStatus, onSyncStatus, signingInfo } from "./drive.js";
import { KINDS, MAX_FILE_BYTES, extOf, youtubeId, youtubeStart, cleanUrl, kindForUrl, kindForFile, titleFromName, fmtTime, parseTime, addMark, fmtSize, codeLang } from "./materials.js";
import { searchEntries } from "./search.js";
import { runCode, stopCode, warmPython, PY_PACKAGES } from "./runner.js";
import { createEditor, editorIndent, editorInsert } from "./editor.js";
import { burst } from "./confetti.js";
import { initChat, refreshChat } from "./chat.js";
import { BUILTIN_PLANS, builtinPlanId, builtinAction, findBuiltin, lessonsDueBy } from "./builtin-plans.js";

// ---------- config ----------
const DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const DAY_NAMES = { Mon: "Monday", Tue: "Tuesday", Wed: "Wednesday", Thu: "Thursday", Fri: "Friday", Sat: "Saturday", Sun: "Sunday" };
const STATUSES = ["Not started", "In progress", "Done"];
const PHASES = [
  { name: "Phase 1", label: "Foundations", weeks: [1, 2, 3, 4] },
  { name: "Phase 2", label: "Deep learning & CV", weeks: [5, 6, 7, 8] },
  { name: "Phase 3", label: "LLMs & systems", weeks: [9, 10, 11] },
  { name: "Final", label: "Interview week", weeks: [12] },
];
const RUBRIC = [
  ["Explain", "Each Wednesday concept aloud in 2 min, no notes"],
  ["Derive", "Key formula or diagram on blank paper"],
  ["Implement", "Saturday project runs from a clean clone"],
  ["Code under time", "Tuesday problems re-solved on Sunday, no hints"],
  ["Interview answers", "5 of 7 questions graded 4/5 or higher"],
  ["Communication", "Audio is structured, few fillers"],
];
const RUBRIC_PASS = 8;
const BACKUP_REMINDER_DAYS = 7;
const SAVE_DELAY_MS = 400;
const QUIZ_SIZE = 5;
const QUIZ_SECONDS = 300;
const DRILL_SECONDS = 120;
const FOCUS_LENGTHS = [25, 40, 60];
const XP = { item: 10, project: 25, quizCorrect: 15, recording: 5, note: 3, page: 3, lesson: 10, review: 2 };
const REMINDER_ID = 101;
const FOCUS_NOTIFY_ID = 202;
const WEEKS = roadmap.weeks;
const TOPICS = { ...topicsP1, ...topicsP2, ...topicsP3 };
const TOPIC_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const RES_KINDS = { doc: ["book", "Read", "b2"], video: ["play", "Watch", "b1"], practice: ["bolt", "Practise", "b3"] };

// ---------- state ----------
const state = { settings: {}, progress: {}, notes: [], projects: [], recordings: [], plans: [], pages: [], files: [], snippets: [] };
const ui = {
  planFilter: "all", notesQuery: "", notesWeek: "all", projFilter: "all", audioFilter: "all",
  newPlan: { topic: "", goal: "", level: "beginner", weeks: 4, daysPerWeek: 5, minutesPerDay: 40, detail: "standard", style: "balanced", background: "" },
  importText: "", importResult: null, importSource: null,
  lessonStep: {}, lessonQuiz: {}, review: null, helper: null, aiProvider: null, aiModelList: {},
  matFilter: "all", searchQuery: "",
};
let lastRoute = "";
let saveTimer = null;
const recorder = new Recorder();
let recTimer = null;
let recContext = null;
let quiz = null;
let quizTimer = null;
let focus = { minutes: 40, endsAt: 0, remaining: 40 * 60, running: false, finished: false };
let focusTimer = null;
let wakeLock = null;
let drill = null;
let drillTimer = null;
const player = new Audio();
let playingId = null;
const blobUrls = new Map();

// ---------- helpers ----------
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const mdi = (s) => marked.parseInline(s || "");
const mdb = (s) => marked.parse(s || "");
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const icon = (name) => `<svg class="ic" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const fmtDateTime = (iso) => new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const fmtDur = (s) => `${Math.floor((s || 0) / 60)}:${String(Math.floor(s || 0) % 60).padStart(2, "0")}`;
const fmtClock = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s) % 60).padStart(2, "0")}`;
const native = () => Capacitor.isNativePlatform();
const plain = (s) => String(s || "").replace(/[`*_]/g, "");

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove("show"), 2600);
}

async function tap() {
  if (native()) try { await Haptics.impact({ style: ImpactStyle.Light }); } catch {}
}
async function cheer() {
  if (native()) try { await Haptics.notification({ type: NotificationType.Success }); } catch {}
  burst();
}

function startOfDay(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); return x; }
function mondayOf(d) { const x = startOfDay(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; }
const fmtDay = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
function dateKey(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function ring(pct, size = 112, stroke = 12, color = "url(#ringGrad)") {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return `<svg viewBox="0 0 ${size} ${size}"><defs><linearGradient id="ringGrad"><stop offset="0" style="stop-color:var(--ring-a)"/><stop offset="1" style="stop-color:var(--ring-b)"/></linearGradient></defs>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" style="stroke:var(--ring-track)" stroke-width="${stroke}"/>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}" stroke-linecap="round"
      stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - Math.min(1, Math.max(0, pct)))}" style="transition:stroke-dashoffset .6s"/></svg>`;
}
const bar = (pct) => `<div class="bar"><span style="width:${pct}%"></span></div>`;

// seeded shuffle so the daily quiz is stable for the day
function rng(seedStr) {
  let h = 1779033703 ^ seedStr.length;
  for (let i = 0; i < seedStr.length; i++) { h = Math.imul(h ^ seedStr.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
  return () => { h = Math.imul(h ^ (h >>> 16), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296; };
}
function shuffle(arr, rand) { const a = [...arr]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }

// ---------- persistence ----------
async function load() {
  state.settings = (await db.get("kv", "settings")) || {};
  state.progress = (await db.get("kv", "progress")) || {};
  state.notes = await db.getAll("notes");
  state.projects = await db.getAll("projects");
  state.recordings = await db.getAll("recordings");
  state.plans = await db.getAll("plans");
  state.pages = await db.getAll("pages");
  state.files = await db.getAll("files");
  state.snippets = await db.getAll("snippets");
  pageUrls.forEach((h) => URL.revokeObjectURL(h.url));
  pageUrls.clear();
  fileUrls.forEach((u) => URL.revokeObjectURL(u));
  fileUrls.clear();
  searchIndex = null;
  const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  if (!state.settings.seeded) {
    for (const w of WEEKS) {
      if (!w.project || state.projects.some((p) => p.id === `w${w.week}`)) continue;
      const p = { id: `w${w.week}`, title: cap(plain(w.project.title)), week: w.week, status: "Not started", requirements: w.project.items,
        repoUrl: "", results: "", notes: "", createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
      await db.put("projects", p, undefined, { mt: 1 }); // seed data never wins a sync merge against a real edit
      state.projects.push(p);
    }
    state.settings.seeded = true;
    await saveSettings();
  }
  for (const p of state.projects) if (/^[a-z]/.test(p.title)) { p.title = cap(p.title); await db.put("projects", p, undefined, { mt: p._mt || 1 }); }
  await dedupeBuiltins();
}
// A restore or a sync from another phone can bring a second copy of a built-in plan. Keep the copy
// with the most progress and drop untouched duplicates (a copy with any progress is never removed).
async function dedupeBuiltins() {
  const touched = (p) => Object.keys(p.progress?.lessons || {}).length + Object.keys(p.progress?.cards || {}).length;
  for (const e of BUILTIN_PLANS) {
    const copies = state.plans.filter((p) => p.builtinId === e.builtinId || (!p.builtinId && p.title === e.title));
    if (copies.length < 2) continue;
    copies.sort((a, b) => touched(b) - touched(a) || (a.createdAt || "").localeCompare(b.createdAt || ""));
    for (const extra of copies.slice(1)) {
      if (touched(extra)) continue;
      await db.remove("plans", extra.id);
      state.plans = state.plans.filter((x) => x.id !== extra.id);
      if (state.settings.activeTrack === extra.id) { state.settings.activeTrack = copies[0].id; await saveSettings(); }
    }
  }
}
// Plans that ship with the app: install once, upgrade in place when a newer version ships.
async function fetchBuiltin(entry) {
  const res = await fetch(entry.file, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const { plan, errors } = validatePlan(await res.json());
  if (!plan) throw new Error(errors[0] || "invalid plan");
  return plan;
}
async function ensureBuiltinPlans() {
  let changed = false;
  state.settings.builtinPlans ||= {};
  for (const entry of BUILTIN_PLANS) {
    let shipped;
    try { shipped = await fetchBuiltin(entry); } catch (e) { console.warn("built-in plan", entry.file, e); continue; }
    const { action, plan } = builtinAction(state.plans, state.settings.builtinPlans, entry, shipped);
    if (action === "upgrade") {
      await db.put("plans", plan);
      state.plans = state.plans.map((p) => (p.id === plan.id ? plan : p));
      state.settings.builtinPlans[entry.builtinId] = shipped.version || 1;
      changed = true;
    } else if (action === "install") {
      await installBuiltin(entry, shipped);
      changed = true;
    } else if (findBuiltin(state.plans, entry) && state.settings.builtinPlans[entry.builtinId] !== (shipped.version || 1)) {
      state.settings.builtinPlans[entry.builtinId] = shipped.version || 1;
      changed = true;
    }
  }
  if (changed) await saveSettings();
  return changed;
}
async function installBuiltin(entry, shipped) {
  const now = new Date().toISOString();
  const plan = { ...shipped, id: builtinPlanId(entry.builtinId), source: "built-in", createdAt: now, updatedAt: now, progress: freshPlanProgress() };
  await db.put("plans", plan);
  state.plans.push(plan);
  state.settings.builtinPlans ||= {};
  state.settings.builtinPlans[entry.builtinId] = shipped.version || 1;
  if (!state.settings.activeTrack || state.settings.activeTrack === "roadmap") state.settings.activeTrack = plan.id;
  return plan;
}
const saveSettings = () => db.put("kv", state.settings, "settings");
const saveProgress = () => db.put("kv", state.progress, "progress");
function markActive() {
  state.progress._activity = state.progress._activity || {};
  state.progress._activity[dateKey()] = true;
}

// ---------- progress maths ----------
const projectFor = (week) => state.projects.find((p) => p.id === `w${week}`);
function weekItems(w) {
  const n = w.week;
  const items = w.days.map((d) => !!state.progress[`w${n}.day.${d.day}`]);
  if (w.project) items.push(projectFor(n)?.status === "Done");
  w.sunday.forEach((_, i) => items.push(!!state.progress[`w${n}.sun.${i}`]));
  items.push(!!state.progress[`w${n}.pass`]);
  return items;
}
const weekPct = (w) => { const i = weekItems(w); return Math.round((i.filter(Boolean).length / i.length) * 100); };
function overallPct() {
  let d = 0, t = 0;
  for (const w of WEEKS) { const i = weekItems(w); d += i.filter(Boolean).length; t += i.length; }
  return Math.round((d / t) * 100);
}
function rubricScore(n) {
  const r = state.progress[`w${n}.rubric`];
  if (!r || !r.some((v) => v !== null && v !== undefined)) return null;
  return r.reduce((a, v) => a + (v || 0), 0);
}
function xpTotal() {
  const items = Object.entries(state.progress).filter(([k, v]) => v === true && /^w\d+\.(day|sun|pass|\w{3}\.st)/.test(k)).length;
  return items * XP.item + state.projects.filter((p) => p.status === "Done").length * XP.project
    + (state.progress._quizCorrect || 0) * XP.quizCorrect + state.recordings.length * XP.recording + state.notes.length * XP.note + state.pages.length * XP.page + planXp();
}
function streak() {
  const a = state.progress._activity || {};
  const d = new Date();
  if (!a[dateKey(d)]) d.setDate(d.getDate() - 1);
  let n = 0;
  while (a[dateKey(d)]) { n++; d.setDate(d.getDate() - 1); }
  return n;
}
function position() {
  if (!state.settings.startDate) return null;
  const start = mondayOf(new Date(state.settings.startDate + "T00:00:00"));
  const today = startOfDay(new Date());
  const diff = Math.round((today - start) / 86400000);
  const day = DAY_ORDER[(today.getDay() + 6) % 7];
  if (diff < 0) return { before: true, daysUntil: -diff, week: 1, day };
  const week = Math.floor(diff / 7) + 1;
  return { week: Math.min(week, 12), after: week > 12, day };
}
const currentWeek = () => position()?.week || 1;
const initial = () => (state.settings.name || "Me").trim().charAt(0).toUpperCase();

// ---------- shared pieces ----------
function head({ title, hello, back, right = "" }) {
  return `<div class="head">${back ? `<a class="circle" href="${back}" aria-label="Back">${icon("back")}</a>` : ""}
    <div class="titles">${hello ? `<div class="hello">${hello}</div>` : ""}<h1>${title}</h1></div>${right}</div>`;
}
const headRight = () => `<a class="circle" href="#/search" aria-label="Search">${icon("search")}</a><button class="circle" data-action="reminders" aria-label="Reminders">${icon("bell")}${state.settings.reminder?.on ? '<span class="dot"></span>' : ""}</button>
  <a class="circle dark" href="#/settings" aria-label="Profile and settings">${esc(initial())}</a>`;
const tick = (on, attrs = "", size = "") => `<button class="tick ${size} ${on ? "on" : ""}" ${attrs} aria-pressed="${on}">${icon("check")}</button>`;
function checkRow(key, label) {
  const on = !!state.progress[key];
  return `<div class="check" data-action="toggle" data-key="${key}"><span class="tick sm ${on ? "on" : ""}">${icon("check")}</span><span class="label">${mdi(label)}</span></div>`;
}
function chips(items, current, action) {
  return `<div class="chips">${items.map(([id, label, n]) => `<button class="chip ${current === id ? "on" : ""}" data-action="${action}" data-val="${id}">${esc(label)}${n !== undefined ? `<span class="n">${n}</span>` : ""}</button>`).join("")}</div>`;
}
function backupBanner() {
  const last = state.settings.lastBackup;
  const hasData = state.notes.length || state.recordings.length || Object.keys(state.progress).length > 1;
  if (!hasData) return "";
  const days = last ? Math.floor((Date.now() - new Date(last)) / 86400000) : null;
  if (days !== null && days < BACKUP_REMINDER_DAYS) return "";
  return `<div class="banner">${icon("cloud")}<div><b>${last ? `Backed up ${days} days ago` : "Not backed up yet"}</b><br>Save a copy to Google Drive.</div><button class="btn sm dark" data-action="backup">Back up</button></div>`;
}

// ---------- views ----------
const routes = [
  [/^#\/today$/, viewHome, "today"],
  [/^#\/library$/, viewLearn, "library"],
  [/^#\/learn$/, viewLearn, "library"],
  [/^#\/new-plan$/, viewNewPlan, "library"],
  [/^#\/import$/, viewImport, "library"],
  [/^#\/track\/([\w-]+)$/, viewTrack, "library"],
  [/^#\/lesson\/([\w-]+)\/([\w-]+)$/, viewLesson, "library"],
  [/^#\/review$/, viewReview, "library"],
  [/^#\/settings\/ai$/, viewAiSettings, "profile"],
  [/^#\/stats$/, viewStats, "stats"],
  [/^#\/plan$/, viewPlan, "library"],
  [/^#\/week\/(\d+)$/, viewWeek, "library"],
  [/^#\/topic\/(\d+)\.(\w{3})$/, viewTopic, "library"],
  [/^#\/notes$/, viewNotes, "library"],
  [/^#\/pages$/, viewPages, "library"],
  [/^#\/note\/(.+)$/, viewNote, "library"],
  [/^#\/projects$/, viewProjects, "library"],
  [/^#\/project\/(.+)$/, viewProject, "library"],
  [/^#\/audio$/, viewAudio, "library"],
  [/^#\/materials$/, viewMaterials, "library"],
  [/^#\/file\/(.+)$/, viewFile, "library"],
  [/^#\/search$/, viewSearch, "library"],
  [/^#\/code$/, viewCode, "code"],
  [/^#\/code\/(.+)$/, viewSnippet, "code"],
  [/^#\/settings$/, viewSettings, "profile"],
  [/^#\/guide$/, viewGuide, "profile"],
  [/^#\/quiz$/, viewQuiz, "", true],
  [/^#\/focus$/, viewFocus, "", true],
  [/^#\/drill(?:\/(\d+)\.(\d+))?$/, viewDrill, "", true],
];

let lastCountRoute = "";
// Web sidebar footer: streak and roadmap progress, always in view on desktop.
function sideFoot() {
  const el = document.getElementById("sideFoot");
  if (!el || native()) return;
  const plan = activePlan();
  const pct = plan ? planCounts(plan).pct : overallPct();
  el.innerHTML = `<div class="sf-row"><span class="c-flame">${icon("flame")}</span><b>${streak()}</b><span class="muted">day streak</span></div>
    <div class="sf-name">${esc(plan ? plan.title : "AI/ML roadmap")}</div>${bar(pct)}<div class="small muted">${pct}% done</div>`;
}
// Numbers on Home count up once when the page opens.
function countUp() {
  if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
  document.querySelectorAll("[data-count]").forEach((el) => {
    const to = Number(el.dataset.count) || 0;
    if (to <= 0) return;
    const t0 = performance.now();
    const dur = Math.min(900, 300 + to * 8);
    const step = (now) => {
      const p = Math.min(1, (now - t0) / dur);
      el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3)));
      if (p < 1 && el.isConnected) requestAnimationFrame(step);
    };
    el.textContent = "0";
    requestAnimationFrame(step);
  });
}
function render() {
  const hash = location.hash || "#/today";
  if (!state.settings.startDate && !state.settings.onboarded && hash !== "#/settings") return renderOnboarding();
  for (const [re, fn, tab, immersive] of routes) {
    const m = hash.match(re);
    if (!m) continue;
    const html = fn(...m.slice(1));
    const v = $("#view");
    v.innerHTML = html;
    if (hash !== lastRoute) {
      v.classList.remove("view-enter");
      void v.offsetWidth;
      v.classList.add("view-enter");
      window.scrollTo(0, 0);
    }
    lastRoute = hash;
    document.body.classList.toggle("focus-mode", !!immersive);
    document.body.classList.toggle("wide", /^#\/(code|file)\//.test(hash));
    document.querySelectorAll(".tabbar a").forEach((a) => a.classList.toggle("active", a.dataset.tab === tab));
    syncPlayerUi();
    sideFoot();
    if (hash !== lastCountRoute) { lastCountRoute = hash; countUp(); }
    mountView();
    refreshChat();
    return;
  }
  location.hash = "#/today";
}

// What the floating chat sends as "the page the learner has open". Plain text, capped.
function pageContext() {
  const hash = location.hash || "";
  const clip = (t, n) => (t.length > n ? `${t.slice(0, n)}\n…(cut)` : t);
  const list = (title, xs) => (xs?.length ? `${title}:\n${xs.map((x) => `- ${x}`).join("\n")}` : "");
  let m = hash.match(/^#\/lesson\/([\w-]+)\/([\w-]+)$/);
  if (m) {
    const plan = planById(m[1]);
    const f = plan && findLesson(plan, m[2]);
    if (!f) return null;
    const { l } = f;
    const sols = (l.solutions || []).map((x) => `### ${x.kind === "dsa" ? "DSA" : "Exercise"} solution: ${x.title}\n${x.approach || ""}${x.code ? `\n\`\`\`python\n${clip(x.code, 2500)}\n\`\`\`` : ""}`);
    const text = [`Plan: ${plan.title}`, `Module: ${f.m.title}`, `Lesson: ${l.title}`, list("Objectives", l.objectives),
      l.content ? `Lesson text:\n${clip(l.content, 7000)}` : "", list("Key points", l.keyPoints),
      l.practice ? `Practice:\n${clip(l.practice, 2500)}` : "", l.aiNotes ? `Extra explanation:\n${clip(l.aiNotes, 2500)}` : "",
      sols.length ? `Worked solutions shown in the app:\n${clip(sols.join("\n\n"), 7000)}` : ""].filter(Boolean).join("\n\n");
    return { label: l.title, text };
  }
  m = hash.match(/^#\/track\/([\w-]+)$/);
  if (m) {
    const plan = planById(m[1]);
    if (!plan) return null;
    return { label: plan.title, text: [`Plan: ${plan.title}`, plan.summary, ...plan.modules.map((x) => `${x.title}: ${x.lessons.map((l) => l.title).join("; ")}`)].filter(Boolean).join("\n") };
  }
  m = hash.match(/^#\/topic\/(\d+)\.(\w{3})$/);
  if (m) {
    const n = Number(m[1]);
    const t = TOPICS[`${n}.${m[2]}`];
    const row = WEEKS[n - 1]?.days.find((d) => d.day === m[2]);
    if (!t || !row) return null;
    const label = `Week ${n} ${m[2]}: ${plain(row.topic)}`;
    return { label, text: [label, `Tasks: ${plain(row.tasks)}`, list("What to cover", t.sub.map(plain)), list("What interviewers probe", t.focus.map(plain)), list("Common mistakes", t.mistakes.map(plain))].filter(Boolean).join("\n\n") };
  }
  m = hash.match(/^#\/code\/(.+)$/);
  if (m) {
    const s = state.snippets.find((x) => x.id === m[1]);
    if (!s) return null;
    const ed = document.getElementById("codeEditor");
    const code = ed && ed.dataset.id === s.id ? ed.value : s.code;
    const run = labRuns.get(s.id);
    const link = topicLink(s.linkType, s.linkId);
    return { label: s.title, text: [`Code lab (${LANGS[s.lang]}): ${s.title}`, link ? `Linked to: ${link.text}` : "",
      `Code:\n\`\`\`${s.lang === "python" ? "python" : "javascript"}\n${clip(code || "", 8000)}\n\`\`\``,
      run ? `Last run output${run.ok === false ? " (it ended with an error)" : ""}:\n${clip(run.out || "(nothing printed)", 4000)}` : "Not run yet."].filter(Boolean).join("\n\n") };
  }
  m = hash.match(/^#\/file\/(.+)$/);
  if (m) {
    const f = state.files.find((x) => x.id === m[1]);
    if (!f) return null;
    const link = topicLink(f.linkType, f.linkId);
    return { label: f.title, text: [`${KINDS[f.kind]?.label || "File"}: ${f.title}`, f.url ? `Link: ${f.url}` : f.name ? `File: ${f.name}` : "", link ? `Linked to: ${link.text}` : "",
      f.marks?.length ? `Bookmarks:\n${f.marks.map((x) => `- ${fmtTime(x.t)} ${x.text || ""}`).join("\n")}` : "", f.note ? `The learner's notes:\n${clip(f.note, 4000)}` : ""].filter(Boolean).join("\n\n") };
  }
  m = hash.match(/^#\/week\/(\d+)$/);
  if (m) {
    const w = WEEKS[Number(m[1]) - 1];
    if (!w) return null;
    return { label: `Week ${w.week}`, text: [`Week ${w.week}`, ...w.days.map((d) => `${d.day}: ${plain(d.topic)} (${plain(d.tasks)})`)].join("\n") };
  }
  return null;
}

function renderOnboarding() {
  document.body.classList.add("focus-mode");
  $("#view").innerHTML = `<div class="onboard view-enter">${scene("welcome")}
    <h1>Learn anything,<br>one day at a time</h1>
    <p>Start with the 12-week AI/ML interview roadmap, or turn any topic into a guided plan with lessons, quizzes and flashcards.</p>
    <div style="flex:1;min-height:6px"></div>
    <label class="field has-ic"><span>Your name</span>${icon("user")}<input id="nameInput" placeholder="Akash" value="${esc(state.settings.name || "")}"></label>
    <label class="field has-ic"><span>Week 1 starts on (Monday)</span>${icon("calendar")}<input type="date" id="startInput" value="${dateKey(mondayOf(new Date()))}"></label>
    <button class="btn primary wide big" data-action="saveStart">Start the AI/ML roadmap ${icon("arrow")}</button>
    <button class="btn ghost wide" data-action="onboardOwn" style="margin-top:8px">${icon("sparkle")} Learn a different topic</button></div>`;
}

function viewToday() {
  const pos = position();
  const w = WEEKS[pos.week - 1];
  const n = w.week;
  const qr = state.progress[`quiz.${dateKey()}`];
  const hello = `Hi ${esc(state.settings.name || "there")} 👋`;
  let task = "";
  if (pos.before) {
    task = `<div class="card"><div class="eyebrow">${icon("timer")} Coming up</div><h3>Week 1 starts in ${pos.daysUntil} day${pos.daysUntil > 1 ? "s" : ""}</h3><p class="muted">Take the daily quiz or browse Week 1 meanwhile.</p><a class="btn wide" href="#/week/1">Preview Week 1</a></div>`;
  } else {
    const row = w.days.find((d) => d.day === pos.day);
    if (row) {
      const key = `w${n}.day.${row.day}`;
      task = `<div class="card"><div class="eyebrow">${icon("timer")} ${DAY_NAMES[row.day]} · 40 min</div>
        <div class="task-top"><div class="t">${mdi(row.topic)}</div>${tick(state.progress[key], `data-action="toggle" data-key="${key}"`)}</div>
        <div class="tasks">${mdi(row.tasks)}</div>
        ${TOPICS[`${n}.${row.day}`] ? `<a class="topic-link" href="#/topic/${n}.${row.day}">${icon("book")}<span><b>Open topic guide</b><br><small>${subProgress(n, row.day)} · focus points · videos & docs</small></span>${icon("chev")}</a>` : ""}
        <a class="btn dark wide" href="#/focus">${icon("timer")} Start 40-min focus</a></div>`;
    } else if (pos.day === "Sat" && w.project) {
      const p = projectFor(n);
      task = `<div class="card"><div class="eyebrow">${icon("box")} Saturday · project day</div>
        <div class="task-top"><div class="t">${esc(p.title)}</div>${tick(p.status === "Done", `data-action="projDone" data-id="${p.id}"`)}</div>
        <ul class="tasks">${w.project.items.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul>
        <div class="row stretch"><a class="btn" href="#/project/${p.id}">Open project</a><button class="btn dark" data-action="record" data-title="${esc(p.title)} explanation" data-ltype="project" data-lid="${p.id}" data-week="${n}">${icon("mic")} Explain</button></div></div>`;
    } else {
      task = `<div class="card"><div class="eyebrow">${icon("star")} ${DAY_NAMES[pos.day]} · review, then rest</div>
        ${w.sunday.map((s, i) => checkRow(`w${n}.sun.${i}`, s)).join("") || `<p>${mdi(w.days[w.days.length - 1]?.tasks || "")}</p>`}
        <button class="btn dark wide" data-action="journal" data-week="${n}" style="margin-top:8px">${icon("note")} Write this week's journal</button></div>`;
    }
  }
  return `${head({ title: pos.after ? "All done" : `Week ${n}`, hello, right: headRight() })}
    ${homeBody([
      [homePills(), "none"],
      [trackBar("AI/ML interview roadmap"), "side"],
      [backupBanner(), "top"],
      [`<a class="card hero ${qr ? "done-today" : ""}" href="#/quiz">
      <div class="hero-top"><h2>Daily Quiz</h2><span class="tag">5 min</span></div>
      <p>${qr ? `You scored ${qr.score}/${qr.total} today. Tap to try again.` : `${QUIZ_SIZE} questions from Weeks 1–${Math.max(1, Math.min(11, n))}.<br>Your daily challenge is waiting!`}</p>
      <div class="hero-art">${scene("quiz")}</div>
      <span class="play ${qr ? "done" : ""}">${icon(qr ? "check" : "play")}</span></a>`, "side"],
      [task, "main"],
      [reviewCard(), "main"],
      [`<div class="quick">
      <a class="qa" href="#/drill"><span class="bubble b1">${icon("mic")}</span>Mock drill</a>
      <button class="qa" data-action="newNote" data-week="${n}"><span class="bubble b2">${icon("note")}</span>Quick note</button>
      <a class="qa" href="#/week/${n}"><span class="bubble b3">${icon("plan")}</span>Full week</a>
    </div>`, "side"],
    ], dashStats(overallPct(), "Roadmap done"))}`;
}

function scoreHistory() {
  const scores = WEEKS.map((w) => rubricScore(w.week));
  if (!scores.some((s) => s !== null)) return "";
  return `<div class="card"><h3>Weekly rubric</h3><div class="spark">${scores.map((s, i) =>
    `<div class="sbar ${s !== null ? "has" : ""} ${s !== null && s >= RUBRIC_PASS ? "ok" : ""}"><span style="height:${((s || 0) / 12) * 100}%"></span><small>${i + 1}</small></div>`).join("")}</div>
    <p class="small muted" style="margin:0">8+ out of 12 means the week stuck.</p></div>`;
}

function viewStats() {
  const pos = position();
  const n = pos?.week || 1;
  const w = WEEKS[n - 1];
  const days = [];
  for (let i = 6; i >= 0; i--) {
    const d = new Date(); d.setDate(d.getDate() - i);
    const k = dateKey(d);
    days.push({ label: "SMTWTFS"[d.getDay()], act: !!(state.progress._activity || {})[k], q: state.progress[`quiz.${k}`] });
  }
  const quizDays = Object.keys(state.progress).filter((k) => k.startsWith("quiz.")).length;
  return `${head({ title: "Stats", hello: "Your progress" })}
    <div class="stat-grid">
      <div class="stat"><div class="sv"><span class="c-flame">${icon("flame")}</span>${streak()}</div><div class="sl">day streak</div></div>
      <div class="stat"><div class="sv"><span class="c-bolt">${icon("bolt")}</span>${xpTotal()}</div><div class="sl">total XP</div></div>
      <div class="stat"><div class="sv">${quizDays}</div><div class="sl">${quizDays === 1 ? "quiz" : "quizzes"} taken</div></div>
      <div class="stat"><div class="sv">${state.notes.length + state.recordings.length}</div><div class="sl">notes + recordings</div></div>
    </div>
    <div class="card progress-card">
      <div class="ring">${ring(weekPct(w) / 100)}<div class="v">${weekPct(w)}%<small>Week ${n}</small></div></div>
      <div><div class="eyebrow">${esc(w.title)}</div>
        <div class="small muted">All 12 weeks</div>${bar(overallPct())}
        <div class="small muted">${overallPct()}% done${rubricScore(n) !== null ? ` · rubric ${rubricScore(n)}/12` : ""}</div></div>
    </div>
    <div class="card"><h3>Last 7 days</h3>
      <div class="qdays">${days.map((d) => `<div><i class="${d.act ? "on" : ""}">${d.q ? d.q.score : d.act ? icon("check") : ""}</i>${d.label}</div>`).join("")}</div>
      <p class="small muted" style="margin:10px 0 0">Filled circles are active days; numbers are your daily quiz score.</p></div>
    ${studyCard()}
    ${plansStatsCard()}
    <div class="card"><h3>Roadmap week by week</h3><div class="wk-bars">${WEEKS.map((x) => `<a href="#/week/${x.week}"><span class="muted">Week ${x.week}</span>${bar(weekPct(x))}<b>${weekPct(x)}%</b></a>`).join("")}</div></div>
    ${scoreHistory()}`;
}

function studyCard() {
  const days = [];
  for (let i = 6; i >= 0; i--) { const d = new Date(); d.setDate(d.getDate() - i); days.push({ label: "SMTWTFS"[d.getDay()], m: studyMinutes(dateKey(d)) }); }
  const goal = dailyGoal();
  const max = Math.max(goal, ...days.map((d) => d.m), 1);
  const total = days.reduce((a, d) => a + d.m, 0);
  return `<div class="card"><div class="row between"><h3 style="margin:0">Study time</h3><span class="tag lav">${total} min this week</span></div>
    <div class="mins">${days.map((d) => `<div class="${d.m >= goal ? "met" : ""}"><span style="height:${(d.m / max) * 100}%"></span><small>${d.label}</small></div>`).join("")}<i class="goal-line" style="bottom:calc(20px + (100% - 20px) * ${(goal / max).toFixed(3)})"></i></div>
    <p class="small muted" style="margin:6px 0 0">Daily goal ${goal} min. Counts focus sessions and finished lessons.</p></div>`;
}
function plansStatsCard() {
  if (!state.plans.length) return "";
  const lessons = state.plans.reduce((a, p) => a + planCounts(p).done, 0);
  const reviews = state.plans.reduce((a, p) => a + (p.progress?.reviews || 0), 0);
  return `<div class="card"><h3>Learning plans</h3><div class="mini-stats"><div><b>${lessons}</b><small>lessons</small></div><div><b>${masteredCount(state.plans)}</b><small>cards mastered</small></div><div><b>${reviews}</b><small>reviews</small></div></div>
    ${state.plans.map((p) => { const c = planCounts(p); return `<a class="wk-row" href="#/track/${p.id}"><span class="muted">${esc(p.title)}</span>${bar(c.pct)}<b>${c.pct}%</b></a>`; }).join("")}</div>`;
}

function viewPlan() {
  const pos = position();
  const filters = [["all", "All", 12], ...PHASES.map((p, i) => [String(i), p.name, p.weeks.length])];
  const list = WEEKS.filter((w) => ui.planFilter === "all" || PHASES[Number(ui.planFilter)].weeks.includes(w.week));
  const other = activePlan();
  return `${head({ title: "Roadmap", back: "#/learn" })}
    ${other ? `<div class="banner">${icon("layers")}<div><b>Home shows “${esc(other.title)}”</b><br>Switch Home back to this roadmap?</div><button class="btn sm dark" data-action="setActive" data-id="roadmap">Switch</button></div>` : ""}
    ${!state.settings.startDate ? `<div class="banner">${icon("calendar")}<div><b>No start date yet</b><br>Set one in Profile to follow the roadmap day by day.</div><a class="btn sm dark" href="#/settings">Set</a></div>` : ""}
    ${chips(filters, ui.planFilter, "planFilter")}
    ${list.map((w) => {
      const pct = weekPct(w);
      const score = rubricScore(w.week);
      const current = pos && !pos.after && !pos.before && pos.week === w.week;
      return `<a class="card week-card ${current ? "current" : ""}" href="#/week/${w.week}">
        <div class="thumb">${phaseScene(w.week)}</div>
        <div class="body"><div class="num">Week ${w.week}${current ? " · now" : ""}</div><div class="wt">${esc(w.title)}</div>
        ${bar(pct)}<div class="small muted">${pct}%${score !== null ? ` · rubric ${score}/12` : ""}</div></div></a>`;
    }).join("")}`;
}

function viewWeek(numStr) {
  const n = Number(numStr);
  const w = WEEKS[n - 1];
  if (!w) return viewPlan();
  const phase = PHASES.find((p) => p.weeks.includes(n));
  const recCount = (lid) => state.recordings.filter((r) => r.linkId === lid).length;
  const days = w.days.map((d) => {
    const key = `w${n}.day.${d.day}`;
    const on = !!state.progress[key];
    const has = !!TOPICS[`${n}.${d.day}`];
    return `<div class="day ${on ? "done" : ""}"><div class="dl"><b>${d.day}</b>${tick(on, `data-action="toggle" data-key="${key}"`, "sm")}</div>
      ${has ? `<a class="db" href="#/topic/${n}.${d.day}">` : `<div class="db">`}<div class="topic">${mdi(d.topic)}</div><div class="tasks">${mdi(d.tasks)}</div>
      ${has ? `<div class="open-topic">${icon("book")} ${subProgress(n, d.day)} · open guide ${icon("chev")}</div></a>` : "</div>"}</div>`;
  }).join("");
  let project = "";
  if (w.project) {
    const p = projectFor(n);
    project = `<div class="card"><div class="eyebrow">${icon("box")} Saturday project</div><h3>${esc(p.title)}</h3>
      <ul class="small">${w.project.items.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul>
      ${statusSeg(p)}
      <div class="row stretch"><a class="btn" href="#/project/${p.id}">Open</a>
      <button class="btn dark" data-action="record" data-title="${esc(p.title)} explanation" data-ltype="project" data-lid="${p.id}" data-week="${n}">${icon("mic")} Explain${recCount(p.id) ? ` · ${recCount(p.id)}` : ""}</button></div></div>`;
  }
  const sunday = w.sunday.length ? `<div class="card"><div class="eyebrow">${icon("star")} Sunday checklist</div>${w.sunday.map((s, i) => checkRow(`w${n}.sun.${i}`, s)).join("")}
    <button class="btn wide" data-action="journal" data-week="${n}" style="margin-top:8px">${icon("note")} Write journal</button></div>` : "";
  const questions = w.questions.length ? `<div class="card"><div class="eyebrow">${icon("mic")} Interview questions · your confidence</div>${w.questions.map((q, i) => {
    const key = `w${n}.q.${i}`;
    const conf = state.progress[key] || 0;
    const c = recCount(`q:${n}.${i}`);
    return `<div class="question"><div class="q">${i + 1}. ${mdi(q)}</div><div class="row">
      <div class="conf">${[1, 2, 3, 4, 5].map((v) => `<button class="${conf >= v ? "on" : ""}" data-action="conf" data-key="${key}" data-val="${v}" aria-label="Confidence ${v}">${v}</button>`).join("")}</div>
      <a class="circle sm" href="#/drill/${n}.${i}" aria-label="Drill this question">${icon("mic")}</a></div>${c ? `<div class="small muted" style="margin-top:6px">${c} recorded answer${c > 1 ? "s" : ""}</div>` : ""}</div>`;
  }).join("")}</div>` : "";
  const r = state.progress[`w${n}.rubric`] || [];
  const score = rubricScore(n);
  const rubric = `<div class="card"><div class="eyebrow">${icon("check")} Sunday evaluation</div>${RUBRIC.map(([name, desc], i) => `<div class="rubric"><div><b>${name}</b><div class="small muted">${desc}</div></div>
    <div class="seg">${[0, 1, 2].map((v) => `<button class="${r[i] === v ? "on" : ""}" data-action="rubric" data-week="${n}" data-idx="${i}" data-val="${v}">${v}</button>`).join("")}</div></div>`).join("")}
    <div class="score ${score !== null && score >= RUBRIC_PASS ? "ok" : ""}">Score ${score ?? "–"}/12 ${score === null ? "" : score >= RUBRIC_PASS ? "· week understood" : "· repeat the weak rows next week"}</div></div>`;
  const extra = w.extra ? `<div class="card prose">${mdb(w.extra)}</div>` : "";
  return `${head({ title: `Week ${n}`, back: "#/plan", right: `<a class="circle" href="#/week/${Math.max(1, n - 1)}" aria-label="Previous week" style="transform:scaleX(-1)">${icon("chev")}</a><a class="circle" href="#/week/${Math.min(12, n + 1)}" aria-label="Next week">${icon("chev")}</a>` })}
    <div class="card week-hero"><div class="hero-art">${phaseScene(n)}</div>
      <div class="hero-body"><div class="eyebrow">${phase.name} · ${phase.label}</div><div class="big-title">${esc(w.title)}</div>${bar(weekPct(w))}<div class="small muted">${weekPct(w)}% done</div></div></div>
    <div class="card"><div class="eyebrow">Objectives</div><p style="margin:0">${mdi(w.objectives)}</p></div>
    <div class="card"><div class="eyebrow">${icon("timer")} Daily schedule</div>${days}</div>
    ${project}${extra}${sunday}${questions}${rubric}
    <div class="card"><div class="eyebrow">Skills by the end of the week</div><p>${mdi(w.skills)}</p>
      <div class="eyebrow">Pass if</div>${checkRow(`w${n}.pass`, w.pass)}</div>`;
}

// ----- topic guide -----
function subProgress(n, day) {
  const t = TOPICS[`${n}.${day}`];
  if (!t) return "";
  const done = t.sub.filter((_, i) => state.progress[`w${n}.${day}.st.${i}`]).length;
  return `${done}/${t.sub.length} subtopics`;
}
function topicNeighbours(n, day) {
  const order = [];
  for (const w of WEEKS) for (const d of TOPIC_DAYS) if (TOPICS[`${w.week}.${d}`]) order.push(`${w.week}.${d}`);
  const i = order.indexOf(`${n}.${day}`);
  return [order[i - 1], order[i + 1]];
}
function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return ""; }
}
function viewTopic(numStr, day) {
  const n = Number(numStr);
  const w = WEEKS[n - 1];
  const t = TOPICS[`${n}.${day}`];
  const row = w?.days.find((d) => d.day === day);
  if (!w || !t || !row) return viewWeek(numStr);
  const key = `w${n}.day.${day}`;
  const done = t.sub.filter((_, i) => state.progress[`w${n}.${day}.st.${i}`]).length;
  const [prev, next] = topicNeighbours(n, day);
  const resRow = (r) => {
    const [ic, verb, cls] = RES_KINDS[r.k] || RES_KINDS.doc;
    const search = r.u.includes("youtube.com/results");
    return `<button class="res-row" data-action="openLink" data-url="${esc(r.u)}"><span class="bubble ${cls}">${icon(ic)}</span>
      <span class="rb"><b>${esc(r.t)}</b><small>${verb} · ${search ? "YouTube search" : esc(hostOf(r.u))}</small></span>${icon("chev")}</button>`;
  };
  return `${head({ title: `Week ${n} · ${day}`, back: `#/week/${n}`, right: `${prev ? `<a class="circle" href="#/topic/${prev}" aria-label="Previous topic" style="transform:scaleX(-1)">${icon("chev")}</a>` : ""}${next ? `<a class="circle" href="#/topic/${next}" aria-label="Next topic">${icon("chev")}</a>` : ""}` })}
    <div class="card">
      <div class="eyebrow">${icon("timer")} ${DAY_NAMES[day]} · 40 min</div>
      <div class="task-top"><div class="t">${mdi(row.topic)}</div>${tick(state.progress[key], `data-action="toggle" data-key="${key}"`)}</div>
      <div class="tasks">${mdi(row.tasks)}</div>
      <div class="row stretch"><button class="btn" data-action="topicNote" data-week="${n}" data-day="${day}">${icon("note")} Note</button><button class="btn" data-action="labFor" data-ltype="day" data-lid="${n}.${day}">${icon("code")} Code</button><a class="btn dark" href="#/focus">${icon("timer")} Focus</a></div>
    </div>
    ${materialsCard("day", `${n}.${day}`)}
    ${pagesCard("day", `${n}.${day}`)}
    <div class="card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("list")} What to cover</div><span class="tag ${done === t.sub.length ? "mint" : "lav"}">${done}/${t.sub.length}</span></div>
      ${bar((done / t.sub.length) * 100)}
      ${t.sub.map((s, i) => checkRow(`w${n}.${day}.st.${i}`, s)).join("")}</div>
    <div class="card focus-card"><div class="eyebrow">${icon("star")} Focus on (what interviewers probe)</div>
      <ul class="pts">${t.focus.map((f) => `<li>${mdi(f)}</li>`).join("")}</ul></div>
    <div class="card warn-card"><div class="eyebrow">${icon("x")} Common mistakes</div>
      <ul class="pts">${t.mistakes.map((f) => `<li>${mdi(f)}</li>`).join("")}</ul></div>
    <div class="card"><div class="eyebrow">${icon("play")} Videos, docs & practice</div>
      ${t.res.map(resRow).join("")}
      <p class="small muted" style="margin:10px 0 0">Video links open a YouTube search for that channel and topic, so they always work. Pick the top result from the named creator.</p></div>`;
}

function statusSeg(p) {
  return `<div class="status-seg">${STATUSES.map((s, i) => `<button class="s${i} ${p.status === s ? "on" : ""}" data-action="status" data-id="${p.id}" data-val="${s}">${s}</button>`).join("")}</div>`;
}

// ----- quiz -----
function buildQuiz() {
  const upto = Math.max(1, Math.min(11, currentWeek()));
  const pool = [];
  for (let wk = 1; wk <= upto; wk++) for (const q of quizBank[wk] || []) pool.push({ ...q, week: wk });
  const rand = rng(`${dateKey()}#${state.progress[`quiz.${dateKey()}`] ? Math.random() : 0}`);
  const current = pool.filter((q) => q.week === upto);
  const older = pool.filter((q) => q.week !== upto);
  const picked = [...shuffle(current, rand).slice(0, 2), ...shuffle(older, rand)].slice(0, QUIZ_SIZE);
  const fill = picked.length < QUIZ_SIZE ? shuffle(pool.filter((q) => !picked.includes(q)), rand).slice(0, QUIZ_SIZE - picked.length) : [];
  const questions = shuffle([...picked, ...fill], rand).map((q) => {
    const order = shuffle([0, 1, 2, 3], rand);
    return { q: q.q, why: q.why, week: q.week, o: order.map((i) => q.o[i]), a: order.indexOf(q.a) };
  });
  return { questions, i: 0, picked: null, answers: [], endsAt: Date.now() + QUIZ_SECONDS * 1000, finished: false };
}

function viewQuiz() {
  if (!quiz) quiz = buildQuiz();
  clearInterval(quizTimer);
  if (quiz.finished) return quizResults();
  quizTimer = setInterval(updateQuizTimer, 500);
  const q = quiz.questions[quiz.i];
  const left = Math.max(0, Math.round((quiz.endsAt - Date.now()) / 1000));
  const done = quiz.picked !== null;
  const ok = done && quiz.answers[quiz.i];
  const total = quiz.questions.length;
  return `<div class="quiz">
    <div class="quiz-top"><a class="circle sm" href="#/today" aria-label="Close quiz">${icon("back")}</a>
      <span class="timer-pill ${left < 60 ? "low" : ""}" id="qpill">Time left: <b id="qtime">${fmtClock(left)}</b></span><span style="width:38px"></span></div>
    <div class="qprog"><div class="bar"><span style="width:${((quiz.i + (done ? 1 : 0.0)) / total) * 100}%"></span></div><small>${quiz.i + 1} / ${total}</small></div>
    <div class="qmeta">Week ${q.week}</div>
    <div class="question-text">${esc(q.q)}</div>
    <div class="opts">${q.o.map((o, i) => {
      let cls = "";
      let mark = "";
      if (done) {
        if (i === q.a) { cls = "right"; mark = icon("check"); }
        else if (i === quiz.picked) cls = "picked";
        else cls = "dim";
      }
      return `<button class="opt ${cls}" data-action="pick" data-i="${i}" ${done ? "disabled" : ""}><span class="rd">${mark}</span><span class="tx">${esc(o)}</span></button>`;
    }).join("")}</div>
    ${done ? `<div class="why ${ok ? "ok" : ""}"><span class="bulb">${icon(ok ? "check" : "bulb")}</span><div><b>${ok ? "Nice, that's right." : "Not quite."}</b>${esc(q.why)}</div></div>` : ""}
    <div class="spacer"></div>
    <button class="btn dark wide" data-action="qnext" ${done ? "" : "disabled"}>${quiz.i === total - 1 ? "See results" : "Next"}</button></div>`;
}

function updateQuizTimer() {
  if (!quiz || quiz.finished) return clearInterval(quizTimer);
  const left = Math.max(0, Math.round((quiz.endsAt - Date.now()) / 1000));
  const t = $("#qtime");
  if (t) t.textContent = fmtClock(left);
  if (left < 60) $("#qpill")?.classList.add("low");
  if (left <= 0) finishQuiz();
}

async function finishQuiz() {
  clearInterval(quizTimer);
  quiz.finished = true;
  const score = quiz.answers.filter(Boolean).length;
  const key = `quiz.${dateKey()}`;
  const first = !state.progress[key];
  quiz.xp = first ? score * XP.quizCorrect : 0;
  if (first) state.progress._quizCorrect = (state.progress._quizCorrect || 0) + score;
  if (first || score > (state.progress[key]?.score || 0)) state.progress[key] = { score, total: quiz.questions.length };
  markActive();
  await saveProgress();
  render();
  if (score >= Math.ceil(quiz.questions.length * 0.6)) cheer();
}

function quizResults() {
  const score = quiz.answers.filter(Boolean).length;
  const total = quiz.questions.length;
  const good = score >= Math.ceil(total * 0.6);
  return `<div class="quiz quiz-result">
    <div class="quiz-top"><a class="circle sm" href="#/today" aria-label="Close">${icon("x")}</a><span></span></div>
    <div class="art" style="width:240px">${mascot(good ? "cheer" : "wave", good)}</div>
    <h2>${score === total ? "Perfect round!" : good ? "Great work!" : "Good practice"}</h2>
    <p class="center muted" style="margin:0 0 18px">You got <b style="color:var(--ink)">${score} of ${total}</b> right${quiz.answers.length < total ? " before time ran out" : ""}.</p>
    <div class="pills" style="justify-content:center;margin:0 0 18px"><span class="pill xp">${icon("bolt")} +${quiz.xp} XP</span><span class="pill flame">${icon("flame")} ${streak()}-day streak</span></div>
    <div class="card"><div class="eyebrow">Review</div>${quiz.questions.map((q, i) => `<div class="check"><span class="tick sm ${quiz.answers[i] ? "on" : "no"}">${icon(quiz.answers[i] ? "check" : "x")}</span>
      <span class="label small">${esc(q.q)}<br><b>${esc(q.o[q.a])}</b></span></div>`).join("")}</div>
    <div class="spacer"></div>
    <div class="row stretch"><button class="btn" data-action="quizAgain">Try another</button><a class="btn dark" href="#/today">Done</a></div></div>`;
}

// ----- focus timer -----
function focusLeft() { return focus.running ? Math.max(0, Math.round((focus.endsAt - Date.now()) / 1000)) : focus.remaining; }
function viewFocus() {
  const pos = position();
  const w = WEEKS[(pos?.week || 1) - 1];
  const row = w.days.find((d) => d.day === pos?.day);
  const left = focusLeft();
  const total = focus.minutes * 60;
  clearInterval(focusTimer);
  if (focus.running) focusTimer = setInterval(updateFocus, 500);
  const plan = activePlan();
  const nx = plan && nextLesson(plan);
  const key = !plan && row ? `w${w.week}.day.${row.day}` : null;
  const subtitle = nx ? esc(nx.l.title) : !plan && row ? mdi(row.topic) : "";
  return `${head({ title: "Focus", back: "#/today" })}
    <div class="card center"><div class="focus-ring" id="fring">${ring(left / total, 260, 16)}<div class="v"><b id="ftime">${fmtClock(left)}</b><span>${focus.finished ? "Session complete" : focus.running ? "Stay with it" : "Ready when you are"}</span></div></div>
      ${subtitle ? `<div class="small muted" style="margin:-2px 0 14px">${subtitle}</div>` : ""}
      <div class="lengths">${FOCUS_LENGTHS.map((m) => `<button class="chip ${focus.minutes === m ? "on" : ""}" data-action="focusLen" data-val="${m}" ${focus.running ? "disabled" : ""}>${m} min</button>`).join("")}</div>
      <div class="row stretch"><button class="btn" data-action="focusReset">Reset</button>
      <button class="btn dark" data-action="focusToggle">${icon(focus.running ? "pause" : "play")} ${focus.running ? "Pause" : left < total ? "Resume" : "Start"}</button></div>
      ${focus.finished && key ? `<button class="btn honey wide" style="margin-top:10px" data-action="toggleDone" data-key="${key}">${icon("check")} ${state.progress[key] ? "Today's task is done" : "Mark today's task done"}</button>` : ""}
      ${focus.finished && nx ? `<a class="btn honey wide" style="margin-top:10px" href="#/lesson/${plan.id}/${nx.l.id}">${icon("book")} Back to the lesson</a>` : ""}
    </div>
    <div class="card"><div class="eyebrow">${icon("star")} Focus rules</div><p class="small" style="margin:0">Phone face down, one tab open. Try alone for 20 minutes before asking AI for a hint, and ask for a hint, never the answer.</p></div>`;
}
function updateFocus() {
  const left = focusLeft();
  const t = $("#ftime");
  if (t) t.textContent = fmtClock(left);
  const r = $("#fring svg");
  if (r) r.outerHTML = ring(left / (focus.minutes * 60), 260, 16);
  if (left <= 0 && focus.running) {
    focus.running = false;
    focus.finished = true;
    focus.remaining = 0;
    clearInterval(focusTimer);
    releaseWake();
    addStudySeconds(focus.segStart || focus.minutes * 60);
    focus.segStart = 0;
    markActive();
    saveProgress();
    cheer();
    render();
  }
}
async function requestWake() { try { wakeLock = await navigator.wakeLock?.request("screen"); } catch {} }
function releaseWake() { try { wakeLock?.release(); } catch {} wakeLock = null; }

// ----- drill -----
function pickDrillQuestion(n, i) {
  if (n) return { n: Number(n), i: Number(i) };
  const wk = Math.min(11, currentWeek());
  const qs = WEEKS[wk - 1].questions;
  const conf = qs.map((_, k) => state.progress[`w${wk}.q.${k}`] || 0);
  const min = Math.min(...conf);
  const options = qs.map((_, k) => k).filter((k) => conf[k] === min);
  return { n: wk, i: options[Math.floor(Math.random() * options.length)] };
}
function viewDrill(n, i) {
  const target = n ? `${n}.${i}` : null;
  if (!drill || (target && drill.key !== target)) {
    const q = pickDrillQuestion(n, i);
    drill = { ...q, key: `${q.n}.${q.i}`, phase: "ready", endsAt: 0, saved: null };
  }
  const w = WEEKS[drill.n - 1];
  const q = w.questions[drill.i];
  const left = drill.phase === "recording" ? Math.max(0, Math.round((drill.endsAt - Date.now()) / 1000)) : DRILL_SECONDS;
  const confKey = `w${drill.n}.q.${drill.i}`;
  const conf = state.progress[confKey] || 0;
  let body;
  if (drill.phase === "ready") {
    body = `<div class="art" style="width:100%;max-width:330px;margin:0 auto">${scene("mic")}</div>
      <p class="center muted small" style="margin:0 0 16px">Answer out loud in under 2 minutes: one-line answer, 2–3 points, then an example.</p>
      <button class="btn dark wide" data-action="drillStart">${icon("mic")} Start answering · 2:00</button>`;
  } else if (drill.phase === "recording") {
    body = `<div class="rec-time" id="dtime">${fmtClock(left)}</div><div class="wave on">${"<i></i>".repeat(14)}</div>
      <button class="rec-btn on" data-action="drillStop" aria-label="Stop">${icon("pause")}</button>
      <p class="center muted small">Recording… tap to finish early</p>`;
  } else {
    body = `<div class="art" style="width:200px;margin:0 auto">${mascot("cheer", true)}</div>
      <p class="center" style="margin:0 0 6px"><b>Saved to Recordings.</b> How confident did that feel?</p>
      <div class="conf" style="margin:10px 0 16px">${[1, 2, 3, 4, 5].map((v) => `<button class="${conf >= v ? "on" : ""}" data-action="conf" data-key="${confKey}" data-val="${v}">${v}</button>`).join("")}</div>
      <div class="row stretch"><button class="btn" data-action="drillNext">Next question</button><a class="btn dark" href="#/today">Done</a></div>`;
  }
  clearInterval(drillTimer);
  if (drill.phase === "recording") drillTimer = setInterval(updateDrill, 500);
  return `${head({ title: "Mock drill", back: "#/today" })}
    <div class="card"><div class="eyebrow">Week ${drill.n} · Question ${drill.i + 1}</div><div style="font-size:21px;font-weight:500;line-height:1.35">${mdi(q)}</div></div>
    <div class="card">${body}</div>`;
}
function updateDrill() {
  if (!drill || drill.phase !== "recording") return clearInterval(drillTimer);
  const left = Math.max(0, Math.round((drill.endsAt - Date.now()) / 1000));
  const t = $("#dtime");
  if (t) t.textContent = fmtClock(left);
  if (left <= 0) actions.drillStop();
}

// ----- notes -----
function viewNotes() {
  const q = ui.notesQuery.toLowerCase();
  const weeks = [...new Set(state.notes.map((n) => n.week).filter(Boolean))].sort((a, b) => a - b);
  const filters = [["all", "All", state.notes.length], ...weeks.map((wk) => [String(wk), `Week ${wk}`, state.notes.filter((n) => n.week === wk).length])];
  const notes = state.notes.filter((n) => (ui.notesWeek === "all" || String(n.week) === ui.notesWeek) && (!q || (n.title + " " + n.body).toLowerCase().includes(q)))
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  return `${head({ title: "Notes", back: "#/library", right: `<button class="circle dark" data-action="newNote" aria-label="New note">${icon("plus")}</button>` })}
    <a class="card link-card pg-link" href="#/pages"><span class="pg-lic">${icon("pen")}</span><span class="lt"><b>Handwritten notes</b><small>${state.pages.length ? plural(state.pages.length, "page") : "Photos and sketches of your paper notes"}</small></span>${icon("chev")}</a>
    ${state.notes.length ? `<input class="search" type="search" placeholder="Search your notes" value="${esc(ui.notesQuery)}" data-input="noteSearch">${chips(filters, ui.notesWeek, "notesWeek")}` : ""}
    <div id="noteList">${notesList(notes)}</div>`;
}
function notesList(notes) {
  if (!state.notes.length) return `<div class="empty">${scene("notes")}<h3 style="color:var(--ink)">Your engineering journal</h3><p>Concept summaries in your own words, Sunday reflections, bugs you hit.</p><button class="btn dark" data-action="newNote">${icon("plus")} First note</button></div>`;
  if (!notes.length) return `<div class="empty">No notes match.</div>`;
  return notes.map((n) => `<a class="card note-card" href="#/note/${n.id}"><div class="nt">${esc(n.title || "Untitled")}</div>
    <div class="snippet">${esc((n.body || "").slice(0, 160))}</div>
    <div class="meta">${n.week ? `<span class="tag lav">Week ${n.week}</span>` : ""}<span>${fmtDateTime(n.updatedAt)}</span></div></a>`).join("");
}
function weekSelect(attr, value) {
  return `<select class="input" ${attr}><option value="">No week</option>${WEEKS.map((w) => `<option value="${w.week}" ${Number(value) === w.week ? "selected" : ""}>Week ${w.week}</option>`).join("")}</select>`;
}
function viewNote(id) {
  const n = state.notes.find((x) => x.id === id);
  if (!n) return viewNotes();
  return `${head({ title: "Note", back: "#/notes", right: `<button class="circle" data-action="deleteNote" data-id="${n.id}" aria-label="Delete note">${icon("trash")}</button>` })}
    <input class="title-input" placeholder="Title" value="${esc(n.title)}" data-input="note" data-field="title" data-id="${n.id}">
    <div class="row" style="margin:8px 0 12px"><div style="flex:1">${weekSelect(`data-change="noteWeek" data-id="${n.id}"`, n.week)}</div>
      <button class="btn sm" data-action="template" data-id="${n.id}">${icon("plus")} Journal template</button></div>
    <textarea class="editor" placeholder="Write it in your own words…" data-input="note" data-field="body" data-id="${n.id}">${esc(n.body)}</textarea>
    <div class="small muted center" id="saved" style="margin-top:8px">Saved automatically</div>`;
}

// ----- projects -----
function viewProjects() {
  const counts = STATUSES.map((s) => state.projects.filter((p) => p.status === s).length);
  const filters = [["all", "All", state.projects.length], ...STATUSES.map((s, i) => [s, s, counts[i]])];
  const list = state.projects.filter((p) => ui.projFilter === "all" || p.status === ui.projFilter)
    .sort((a, b) => (a.week || 99) - (b.week || 99) || a.createdAt.localeCompare(b.createdAt));
  return `${head({ title: "Projects", back: "#/library", right: `<button class="circle dark" data-action="newProject" aria-label="New project">${icon("plus")}</button>` })}
    <div class="card" style="display:flex;gap:12px;align-items:center;padding:0 18px 0 0;overflow:hidden">
      <div style="width:150px;flex:none;background:linear-gradient(160deg,#ecebfb,#f6f5ff)">${scene("projects")}</div>
      <div><div class="big-title" style="font-size:22px;margin:0">${counts[2]} of ${state.projects.length} shipped</div><div class="small muted">Each one is an interview story.</div>${bar(state.projects.length ? (counts[2] / state.projects.length) * 100 : 0)}</div></div>
    ${chips(filters, ui.projFilter, "projFilter")}
    ${list.map((p) => {
      const si = STATUSES.indexOf(p.status);
      const audio = state.recordings.filter((r) => r.linkId === p.id).length;
      return `<a class="card proj-card" href="#/project/${p.id}"><div class="proj-num ${p.id.startsWith("w") ? `s${si}` : "custom"}">${p.week || "★"}</div>
        <div style="flex:1;min-width:0"><div style="font-weight:600;line-height:1.3">${esc(p.title)}</div>
        <div class="meta"><span class="tag ${["", "honey", "mint"][si] || ""}">${p.status}</span>${p.repoUrl ? "<span>repo linked</span>" : ""}${audio ? `<span>${audio} audio</span>` : ""}</div></div>${icon("chev")}</a>`;
    }).join("") || `<div class="empty">Nothing here yet.</div>`}`;
}
function viewProject(id) {
  const p = state.projects.find((x) => x.id === id);
  if (!p) return viewProjects();
  const recs = state.recordings.filter((r) => r.linkId === p.id).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  return `${head({ title: "Project", back: "#/projects", right: p.id.startsWith("w") ? "" : `<button class="circle" data-action="deleteProject" data-id="${p.id}" aria-label="Delete project">${icon("trash")}</button>` })}
    <input class="title-input" value="${esc(p.title)}" data-input="project" data-field="title" data-id="${p.id}">
    ${statusSeg(p)}
    <label class="field"><span>Week</span>${weekSelect(`data-change="projectWeek" data-id="${p.id}"`, p.week)}</label>
    ${p.requirements?.length ? `<div class="card"><div class="eyebrow">${icon("box")} Brief</div><ul class="small">${p.requirements.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul></div>` : ""}
    <label class="field"><span>GitHub / repo link</span><input type="url" placeholder="https://github.com/…" value="${esc(p.repoUrl)}" data-input="project" data-field="repoUrl" data-id="${p.id}"></label>
    ${p.repoUrl ? `<a class="btn sm" href="${esc(p.repoUrl)}" target="_blank" rel="noopener">Open repo ↗</a>` : ""}
    <label class="field"><span>Results (numbers, tables, what worked)</span><textarea rows="5" data-input="project" data-field="results" data-id="${p.id}">${esc(p.results)}</textarea></label>
    <label class="field"><span>Notes, bugs, what I'd change</span><textarea rows="6" data-input="project" data-field="notes" data-id="${p.id}">${esc(p.notes)}</textarea></label>
    <div class="card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("mic")} Explanation audio</div>
      <button class="btn sm dark" data-action="record" data-title="${esc(p.title)} explanation" data-ltype="project" data-lid="${p.id}" data-week="${p.week || ""}">Record</button></div>
      ${recs.length ? recs.map((r) => recRow(r, false)).join("") : `<p class="small muted" style="margin:10px 0 0">Record a 5–10 minute walkthrough: problem, design, result, limits.</p>`}</div>`;
}

// ----- audio -----
function linkLabel(r) {
  if (r.linkType === "project") return state.projects.find((p) => p.id === r.linkId)?.title || "Project";
  if (r.linkType === "question") return `Week ${r.week} question`;
  if (r.linkType === "lesson") return planById(String(r.linkId).split(":")[0])?.title || "Lesson";
  if (r.week) return `Week ${r.week}`;
  return "General";
}
function recRow(r, asCard = true) {
  const pct = playingId === r.id && player.currentTime ? Math.min(100, (player.currentTime / (r.duration || 1)) * 100) : 0;
  return `<div class="${asCard ? "card rec-card" : "rec"}"><button class="pbtn ${playingId === r.id && !player.paused ? "playing" : ""}" data-action="play" data-id="${r.id}" aria-label="Play">${icon(playingId === r.id && !player.paused ? "pause" : "play")}</button>
    <div class="rec-body"><div class="rt">${esc(r.title)}</div><div class="bar"><span data-pbar="${r.id}" style="width:${pct}%"></span></div>
    <div class="small muted">${fmtDur(r.duration)} · ${esc(linkLabel(r))} · ${fmtDateTime(r.createdAt)}</div></div>
    <div class="rec-menu"><button data-action="renameRec" data-id="${r.id}" aria-label="Rename">${icon("edit")}</button><button data-action="shareRec" data-id="${r.id}" aria-label="Share">${icon("share")}</button><button data-action="deleteRec" data-id="${r.id}" aria-label="Delete">${icon("trash")}</button></div></div>`;
}
function viewAudio() {
  const kinds = { question: "Questions", project: "Projects", other: "Other" };
  const kindOf = (r) => (r.linkType === "question" ? "question" : r.linkType === "project" ? "project" : "other");
  const filters = [["all", "All", state.recordings.length], ...Object.entries(kinds).map(([k, l]) => [k, l, state.recordings.filter((r) => kindOf(r) === k).length])];
  const recs = state.recordings.filter((r) => ui.audioFilter === "all" || kindOf(r) === ui.audioFilter).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  const total = state.recordings.reduce((a, r) => a + (r.duration || 0), 0);
  return `${head({ title: "Recordings", back: "#/library" })}
    <div class="hero-wrap"><div class="card hero"><div class="hero-art"><span class="tag">${plural(state.recordings.length, "clip")} · ${fmtDur(total)}</span>${scene("mic")}</div>
      <div class="hero-body"><button class="play" data-action="record" data-title="Practice recording" data-ltype="general" data-lid="" data-week="${currentWeek()}" aria-label="New recording">${icon("mic")}</button>
      <h2>Practice out loud</h2><p>Project walkthroughs, interview answers and Friday drills.</p>
      <a class="btn sm" href="#/drill" style="margin-top:12px">${icon("bolt")} Quick mock drill</a></div></div></div>
    ${state.recordings.length ? chips(filters, ui.audioFilter, "audioFilter") : ""}
    ${recs.map((r) => recRow(r)).join("") || (state.recordings.length ? `<div class="empty">Nothing in this filter.</div>` : "")}`;
}
function blobUrl(r) {
  if (!blobUrls.has(r.id)) blobUrls.set(r.id, URL.createObjectURL(r.blob));
  return blobUrls.get(r.id);
}
function syncPlayerUi() {
  document.querySelectorAll(".pbtn").forEach((b) => {
    const on = b.dataset.id === playingId && !player.paused;
    b.classList.toggle("playing", on);
    b.innerHTML = icon(on ? "pause" : "play");
  });
}
player.addEventListener("timeupdate", () => {
  const r = state.recordings.find((x) => x.id === playingId);
  const el = document.querySelector(`[data-pbar="${playingId}"]`);
  if (r && el) el.style.width = `${Math.min(100, (player.currentTime / (r.duration || 1)) * 100)}%`;
});
player.addEventListener("ended", () => { const el = document.querySelector(`[data-pbar="${playingId}"]`); if (el) el.style.width = "0%"; playingId = null; syncPlayerUi(); });
player.addEventListener("pause", syncPlayerUi);
player.addEventListener("play", syncPlayerUi);

// ----- settings & guide -----
function viewSettings() {
  const last = state.settings.lastBackup;
  const rem = state.settings.reminder || {};
  return `${head({ title: "Profile" })}
    <div class="card" style="display:flex;gap:14px;align-items:center">
      <div class="circle dark" style="width:64px;height:64px;font-size:26px">${esc(initial())}</div>
      <div style="flex:1"><input class="title-input" style="font-size:22px" placeholder="Your name" value="${esc(state.settings.name || "")}" data-input="setting" data-field="name">
      <div class="small muted">${xpTotal()} XP · ${streak()}-day streak · ${overallPct()}% of roadmap</div></div></div>
    ${driveCard()}
    ${installCard()}
    <div class="card"><h3>Backup file</h3>
      <p class="small muted">One file with progress, learning plans, notes, projects, handwritten pages, recordings, your materials and your code. ${native() ? "In the share sheet choose <b>Drive</b> or any app to keep it." : "It downloads to this computer."} Files over 20 MB are listed but left out to keep the backup small; Drive sync carries them. API keys are never included.</p>
      <p class="small">${last ? `Last backup ${fmtDateTime(last)}` : "No backup yet."}</p>
      <div class="stack"><button class="btn dark wide" data-action="backup">${icon("cloud")} Save a backup file</button>
      <button class="btn wide" data-action="restore">Restore from a backup file</button></div>
      <input type="file" id="restoreInput" accept="application/json,.json" hidden>
      <p class="small muted" style="margin:10px 0 0">${syncInfo.connected ? "Restoring replaces this device's data with the file, then Drive sync adds back anything newer from your Drive folder." : "Restoring replaces everything on this device."}</p></div>
    <a class="card link-card" href="#/settings/ai"><span class="bubble b3">${icon("sparkle")}</span><span class="lt"><b>AI assistant</b><small>${currentAi().ready ? `${esc(currentAi().name)} is connected` : "Add a Gemini, OpenAI, Claude or OpenRouter key"}</small></span>${icon("chev")}</a>
    <div class="card"><h3>Appearance</h3><div class="seg">${[["system", "System"], ["light", "Light"], ["dark", "Dark"]].map(([v, l]) => `<button class="${themeSetting() === v ? "on" : ""}" data-action="theme" data-val="${v}">${l}</button>`).join("")}</div></div>
    <div class="card"><h3>Daily goal</h3><p class="small muted">Minutes of study a day, from focus sessions and finished lessons.</p>
      <div class="seg">${DAILY_GOALS.map((g) => `<button class="${dailyGoal() === g ? "on" : ""}" data-action="goal" data-val="${g}">${g} min</button>`).join("")}</div></div>
    <div class="card"><h3>Study reminders</h3>
      <div class="setting"><div class="s"><b>Daily reminder</b><div class="small muted">${rem.on ? `Every day at ${rem.time}` : "Off"}</div></div><button class="btn sm" data-action="reminders">Edit</button></div></div>
    <div class="card"><h3>Schedule</h3><label class="field"><span>Week 1 starts (Monday)</span><input type="date" id="startInput" value="${esc(state.settings.startDate || "")}"></label>
      <button class="btn wide" data-action="saveStart">Save schedule</button></div>
    <a class="card" href="#/guide" style="display:flex;gap:12px;align-items:center;font-weight:600">${icon("book")} <span style="flex:1">Guide, rubric and free resources</span>${icon("chev")}</a>
    <p class="small muted center">Roadmap Tracker 2.4 · ${plural(state.plans.length, "plan")} · ${plural(state.notes.length, "note")} · ${plural(state.pages.length, "handwritten page")} · ${plural(state.recordings.length, "recording")} · ${plural(state.files.length, "material")} · ${plural(state.snippets.length, "snippet")}</p>`;
}
function viewGuide() {
  return `${head({ title: "Guide", back: "#/library" })}${Object.values(roadmap.guide).map((s) => `<div class="card prose">${mdb(s)}</div>`).join("")}`;
}

// ---------- learning plans (any topic) ----------
const LESSON_STEPS = [["learn", "Learn"], ["practice", "Practice"], ["quiz", "Quiz"], ["reflect", "Reflect"]];
const DAILY_GOALS = [20, 40, 60, 90];
const PLAN_RES = { video: ["play", "Watch", "b1"], course: ["play", "Course", "b1"], docs: ["book", "Docs", "b2"], article: ["book", "Read", "b2"], book: ["book", "Book", "b2"], practice: ["bolt", "Practise", "b3"], tool: ["bolt", "Tool", "b3"] };
const aiKeys = {}; // provider -> masked key; the key itself is read from secure storage only when a request is sent
let aiBusy = null;
const capFirst = (s) => String(s || "").charAt(0).toUpperCase() + String(s || "").slice(1);
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

const planById = (id) => state.plans.find((p) => p.id === id);
const activePlan = () => (state.settings.activeTrack && state.settings.activeTrack !== "roadmap" ? planById(state.settings.activeTrack) || null : null);
function lessonsOf(plan) {
  const out = [];
  plan.modules.forEach((m, mi) => m.lessons.forEach((l, li) => out.push({ m, l, mi, li })));
  return out;
}
const lessonState = (plan, lid) => plan.progress?.lessons?.[lid] || {};
const lessonDone = (plan, lid) => !!lessonState(plan, lid).done;
function planCounts(plan) {
  const all = lessonsOf(plan);
  const done = all.filter((x) => lessonDone(plan, x.l.id)).length;
  return { done, total: all.length, pct: all.length ? Math.round((done / all.length) * 100) : 0 };
}
const nextLesson = (plan) => lessonsOf(plan).find((x) => !lessonDone(plan, x.l.id)) || null;
function findLesson(plan, lid) {
  const all = lessonsOf(plan);
  const i = all.findIndex((x) => x.l.id === lid);
  return i < 0 ? null : { ...all[i], index: i, prev: all[i - 1] || null, next: all[i + 1] || null, count: all.length };
}
function freshPlanProgress() { return { lessons: {}, cards: {}, reviews: 0, quizCorrect: 0, projects: {} }; }
async function savePlan(plan) {
  plan.updatedAt = new Date().toISOString();
  await db.put("plans", plan);
}
function lessonProgress(plan, lid) {
  plan.progress ||= freshPlanProgress();
  plan.progress.lessons ||= {};
  return (plan.progress.lessons[lid] ||= {});
}
function planPace(plan) {
  const { done, total } = planCounts(plan);
  if (total && done >= total) return { label: "Complete", tone: "mint" };
  let expected = lessonsDueBy(plan, dateKey());
  if (expected === null) {
    const days = Math.max(1, (plan.durationWeeks || 1) * 7);
    const elapsed = Math.floor((startOfDay(new Date()) - startOfDay(new Date(plan.createdAt))) / 86400000) + 1;
    expected = Math.min(total, Math.ceil(total * Math.min(1, elapsed / days)));
  }
  if (plan.startDate && dateKey() < plan.startDate && !done) return { label: `Starts ${fmtDay(plan.startDate)}`, tone: "lav" };
  const diff = done - expected;
  if (diff >= 1) return { label: `${diff} ahead`, tone: "mint" };
  if (diff >= -1) return { label: "On track", tone: "lav" };
  return { label: `${-diff} behind`, tone: "rose" };
}
function addStudySeconds(sec) {
  if (!(sec >= 30)) return;
  const m = (state.progress._study ||= {});
  m[dateKey()] = (m[dateKey()] || 0) + Math.round(sec);
}
const studyMinutes = (k = dateKey()) => Math.round(((state.progress._study || {})[k] || 0) / 60);
const dailyGoal = () => Number(state.settings.dailyGoal) || 40;
function planXp() {
  let x = 0;
  for (const p of state.plans) {
    const pr = p.progress || {};
    x += Object.values(pr.lessons || {}).filter((v) => v.done).length * XP.lesson + (pr.quizCorrect || 0) * XP.quizCorrect + (pr.reviews || 0) * XP.review;
  }
  return x;
}

// ----- AI settings helpers -----
function currentAi() {
  const provider = state.settings.aiProvider;
  const p = PROVIDERS[provider];
  if (!p) return { ready: false };
  const ready = !!aiKeys[provider] || (provider === "custom" && !!state.settings.aiBaseUrl);
  return { provider, name: p.short, ready };
}
async function aiConfig(provider = state.settings.aiProvider) {
  return {
    provider,
    apiKey: await getKey(provider),
    model: (state.settings.aiModels || {})[provider] || PROVIDERS[provider]?.defaultModel || "",
    baseUrl: state.settings.aiBaseUrl || "",
  };
}
async function loadAiKeys() {
  for (const k of Object.keys(PROVIDERS)) {
    try { const v = await getKey(k); if (v) aiKeys[k] = maskKey(v); else delete aiKeys[k]; } catch { delete aiKeys[k]; }
  }
}
async function runAi(label, opts) {
  const token = uid();
  aiBusy = token;
  openSheet(`<div class="busy"><div class="spinner"></div><h3>${esc(label)}</h3>
    <p class="small muted">A full plan can take a few minutes. Keep the app open.</p>
    <button class="btn wide" data-action="aiCancel">Cancel</button></div>`);
  aiBusy = token;
  try {
    const text = await complete(await aiConfig(), opts);
    if (aiBusy !== token) return null;
    return text;
  } finally {
    if (aiBusy === token) closeSheet();
  }
}
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;opacity:0;top:0";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch {}
    ta.remove();
    return ok;
  }
}
async function shareText(text, title) {
  try {
    if (native()) await Share.share({ title, text, dialogTitle: "Send to an AI app" });
    else if (navigator.share) await navigator.share({ title, text });
    else { await copyText(text); toast("Copied. Paste it into any AI chat."); }
  } catch (e) {
    if (!String(e.message || e).toLowerCase().includes("cancel")) toast("Couldn't share: " + (e.message || e));
  }
}

// ----- home for a learning plan -----
function viewHome() {
  const plan = activePlan();
  if (plan) return viewPlanHome(plan);
  if (!state.settings.startDate) return viewNoSchedule();
  return viewToday();
}
function homePills() {
  const mins = studyMinutes();
  return `<div class="pills"><span class="pill flame">${icon("flame")} ${streak()}-day streak</span><span class="pill xp">${icon("bolt")} ${xpTotal()} XP</span>
    <span class="pill goal ${mins >= dailyGoal() ? "met" : ""}">${icon("timer")} ${mins}/${dailyGoal()} min</span></div>`;
}
// Web only: big stat tiles at the top of Home, and Home split into two columns on wide screens.
function weekMinutes() {
  let m = 0;
  for (let i = 0; i < 7; i++) { const d = new Date(); d.setDate(d.getDate() - i); m += studyMinutes(dateKey(d)); }
  return m;
}
function dashStats(pct, pctLabel) {
  const tile = (n, label, sub, cls = "", suffix = "") => `<div class="dstat ${cls}"><div class="dv"><span data-count="${n}">${n}</span>${suffix}</div><div class="dl">${label}</div><div class="ds">${sub}</div></div>`;
  const mins = studyMinutes();
  return `<div class="dash-stats">
    ${tile(streak(), "Day streak", streak() ? "Keep it going today" : "Study today to start one", "accent")}
    ${tile(pct, pctLabel, "Of the whole track", "", "%")}
    ${tile(mins, "Minutes today", `Daily goal ${dailyGoal()} min`, mins >= dailyGoal() ? "met" : "")}
    ${tile(xpTotal(), "Total XP", `${weekMinutes()} min studied this week`)}</div>`;
}
// parts: [html, "main" | "side" | "top"] in the order the phone app shows them.
function homeBody(parts, stats) {
  if (native()) return parts.map(([h]) => h).join("");
  const pick = (slot) => parts.filter(([h, s]) => s === slot && h).map(([h]) => h).join("");
  return `${stats}${pick("top")}<div class="dash"><div class="dash-main">${pick("main")}</div><div class="dash-side">${pick("side")}</div></div>`;
}
function trackBar(name) {
  if (!state.plans.length) return `<a class="track-bar" href="#/new-plan"><span class="tb-ic">${icon("sparkle")}</span><span class="tb-t"><small>New</small><b>Learn any topic with a guided plan</b></span>${icon("chev")}</a>`;
  return `<a class="track-bar" href="#/learn"><span class="tb-ic">${icon("layers")}</span><span class="tb-t"><small>Learning track</small><b>${esc(name)}</b></span><span class="sw">Switch</span></a>`;
}
function reviewCard() {
  const n = dueCards(state.plans).length;
  if (!n) return "";
  return `<a class="card link-card" href="#/review"><span class="bubble b2">${icon("layers")}</span><span class="lt"><b>${plural(n, "flashcard")} to review</b><small>About ${Math.max(1, Math.round(n / 4))} min · locks in what you learned</small></span>${icon("chev")}</a>`;
}
function viewNoSchedule() {
  return `${head({ title: "Home", hello: `Hi ${esc(state.settings.name || "there")} 👋`, right: headRight() })}
    ${native() ? homePills() : dashStats(overallPct(), "Roadmap done")}
    <div class="card"><div class="eyebrow">${icon("plan")} 12-week AI/ML roadmap</div><h3>Pick a start date</h3>
      <p class="small muted">The roadmap is ready whenever you are. Choose the Monday that Week 1 starts.</p>
      <label class="field"><span>Week 1 starts (Monday)</span><input type="date" id="startInput" value="${dateKey(mondayOf(new Date()))}"></label>
      <button class="btn dark wide" data-action="saveStart">Start the roadmap</button></div>
    <a class="card cta-card" href="#/new-plan"><span class="cta-ic">${icon("sparkle")}</span><span class="cb"><b>Or learn something else</b><small>Any topic. AI writes the lessons, quizzes and flashcards.</small></span>${icon("arrow")}</a>`;
}
function viewPlanHome(plan) {
  const c = planCounts(plan);
  const nx = nextLesson(plan);
  const pace = planPace(plan);
  const started = nx && Object.keys(lessonState(plan, nx.l.id)).length;
  const next = nx ? `<div class="card lesson-next">
      <div class="eyebrow">${icon("book")} ${nx.l.date === dateKey() ? "Today" : nx.l.date && nx.l.date < dateKey() ? "Catch up" : "Up next"} · ${esc(nx.m.title)}</div>
      <h3>${esc(nx.l.title)}</h3>
      <div class="meta-row"><span>${icon("timer")} ${nx.l.minutes} min</span>${(nx.l.solutions || []).length ? `<span>${icon("bolt")} ${plural(nx.l.solutions.length, "solution")}</span>` : ""}${nx.l.quiz.length ? `<span>${icon("bulb")} ${plural(nx.l.quiz.length, "question")}</span>` : ""}${nx.l.flashcards.length ? `<span>${icon("layers")} ${plural(nx.l.flashcards.length, "card")}</span>` : ""}</div>
      ${nx.l.objectives.length ? `<ul class="pts small">${nx.l.objectives.slice(0, 3).map((o) => `<li>${safeMdInline(o)}</li>`).join("")}</ul>` : ""}
      <a class="btn primary wide" href="#/lesson/${plan.id}/${nx.l.id}">${icon("play")} ${started ? "Continue lesson" : "Start lesson"}</a></div>`
    : `<div class="card center"><div class="art" style="width:180px;margin:0 auto">${mascot("cheer", true)}</div><h3>You finished every lesson</h3>
      <p class="small muted">Keep reviewing your flashcards${plan.capstone ? " and build the capstone project" : ""}.</p><a class="btn wide" href="#/track/${plan.id}">Open the plan</a></div>`;
  return `${head({ title: "Home", hello: `Hi ${esc(state.settings.name || "there")} 👋`, right: headRight() })}
    ${homeBody([
      [homePills(), "none"],
      [backupBanner(), "top"],
      [`<a class="card track-hero" href="#/track/${plan.id}">
      <div class="ring sm">${ring(c.pct / 100, 76, 8)}<div class="v">${c.pct}%</div></div>
      <div class="th"><div class="eyebrow">${capFirst(plan.level)} · ${c.done}/${c.total} lessons</div><div class="tt">${esc(plan.title)}</div><span class="tag ${pace.tone}">${pace.label}</span></div>${icon("chev")}</a>`, "side"],
      [next, "main"],
      [reviewCard(), "main"],
      [`<div class="quick">
      <a class="qa" href="#/review"><span class="bubble b1">${icon("layers")}</span>Flashcards</a>
      <a class="qa" href="#/focus"><span class="bubble b2">${icon("timer")}</span>Focus</a>
      <a class="qa" href="#/learn"><span class="bubble b3">${icon("list")}</span>All tracks</a>
    </div>`, "side"],
    ], dashStats(c.pct, "Track done"))}`;
}

// ----- learn tab -----
function viewLearn() {
  const roadmapActive = !activePlan();
  const due = dueCards(state.plans).length;
  const done = state.projects.filter((p) => p.status === "Done").length;
  const row = (href, cls, ic, title, sub) => `<a href="${href}"><span class="lic ${cls}">${icon(ic)}</span><span class="lt"><b>${title}</b><small>${sub}</small></span>${icon("chev")}</a>`;
  const trackRow = (href, title, sub, pct, active) => `<a class="card track-row ${active ? "active" : ""}" href="${href}">
    <div class="ring xs">${ring(pct / 100, 52, 6)}<div class="v">${pct}%</div></div>
    <span class="tb"><b>${title}</b><small>${sub}</small></span>${active ? `<span class="tag lav">On Home</span>` : icon("chev")}</a>`;
  const plans = [...state.plans].sort((a, b) => (b.updatedAt || "").localeCompare(a.updatedAt || ""));
  return `${head({ title: "Learn", hello: "Your tracks and tools", right: `<a class="circle" href="#/search" aria-label="Search">${icon("search")}</a>` })}
    <a class="card cta-card" href="#/new-plan"><span class="cta-ic">${icon("sparkle")}</span><span class="cb"><b>New learning plan</b><small>Any topic. AI writes the lessons, quizzes and flashcards.</small></span>${icon("arrow")}</a>
    <div class="section-title">Tracks</div>
    ${trackRow("#/plan", "AI/ML interview roadmap", `12 weeks · ${overallPct()}% complete`, overallPct(), roadmapActive)}
    ${plans.map((p) => { const c = planCounts(p); return trackRow(`#/track/${p.id}`, esc(p.title), `${c.done}/${c.total} lessons · ${capFirst(p.level)}`, c.pct, state.settings.activeTrack === p.id); }).join("")}
    ${BUILTIN_PLANS.filter((e) => !findBuiltin(state.plans, e)).map((e) => `<button class="card track-row add-builtin" data-action="addBuiltin" data-bid="${e.builtinId}">
      <span class="lic c5">${icon("plus")}</span><span class="tb"><b>Add the built-in ${esc(e.title)}</b><small>Ships with the app, with worked solutions</small></span></button>`).join("")}
    <div class="section-title">Tools</div>
    <div class="lib">
      ${row("#/review", "c1", "layers", "Flashcard review", due ? `${due} due today` : "Nothing due right now")}
      ${row("#/import", "c5", "upload", "Import a plan", "Paste an AI answer or open a plan file")}
      ${row("#/materials", "c1", "play", "Your materials", state.files.length ? plural(state.files.length, "item") : "Your videos, PDFs, slides and links")}
      ${row("#/code", "c3", "code", "Code lab", state.snippets.length ? plural(state.snippets.length, "snippet") : "Run Python and JavaScript")}
      ${row("#/notes", "c2", "note", "Notes", plural(state.notes.length, "note"))}
      ${row("#/pages", "c4", "pen", "Handwritten notes", state.pages.length ? plural(state.pages.length, "page") : "Photos and sketches of your notes")}
      ${row("#/projects", "c3", "box", "Projects", `${done} of ${state.projects.length} done`)}
      ${row("#/audio", "c4", "mic", "Recordings", plural(state.recordings.length, "recording"))}
      ${row("#/guide", "c5", "book", "Guide & resources", "Rubric, interview tips, free courses")}
    </div>`;
}

// ----- new plan -----
function npPrompt() { return buildPlanPrompt(ui.newPlan); }
function npCountText() {
  const f = ui.newPlan;
  const n = Math.max(1, Number(f.weeks) || 1) * Math.max(1, Number(f.daysPerWeek) || 1);
  return `${plural(n, "lesson")}${n > 30 && f.detail !== "compact" ? ". For a plan this big, Compact detail is more reliable." : ""}`;
}
function viewNewPlan() {
  const f = ui.newPlan;
  const ai = currentAi();
  const seg = (field, opts) => `<div class="seg">${opts.map(([v, l]) => `<button class="${String(f[field]) === String(v) ? "on" : ""}" data-action="npSet" data-field="${field}" data-val="${v}">${l}</button>`).join("")}</div>`;
  return `${head({ title: "New plan", back: "#/learn" })}
    <div class="card intro-card"><div class="eyebrow">${icon("sparkle")} Learn anything</div>
      <p class="small" style="margin:0">Say what you want to learn. An AI writes a full course for you: daily lessons, trusted resources, practice, quizzes and flashcards. You study it here.</p></div>
    <div class="card form">
      <label class="field"><span>Topic</span><input data-input="np" data-field="topic" value="${esc(f.topic)}" placeholder="e.g. Kubernetes, Spanish, linear algebra"></label>
      <label class="field"><span>Your goal</span><input data-input="np" data-field="goal" value="${esc(f.goal)}" placeholder="e.g. Pass the CKA exam in two months"></label>
      <div class="field"><span>Your level</span>${seg("level", LEVELS.map((l) => [l, capFirst(l)]))}</div>
      <div class="grid2">
        <label class="field"><span>Weeks</span><input type="number" inputmode="numeric" min="1" max="26" data-input="np" data-field="weeks" value="${esc(f.weeks)}"></label>
        <label class="field"><span>Days a week</span><input type="number" inputmode="numeric" min="1" max="7" data-input="np" data-field="daysPerWeek" value="${esc(f.daysPerWeek)}"></label>
      </div>
      <div class="field"><span>Minutes a day</span>${seg("minutesPerDay", [[20, "20"], [40, "40"], [60, "60"], [90, "90"]])}</div>
      <div class="field"><span>Detail</span>${seg("detail", [["compact", "Compact"], ["standard", "Standard"], ["deep", "Deep"]])}</div>
      <div class="field"><span>Teaching style</span>${seg("style", [["balanced", "Balanced"], ["theory", "Theory first"], ["hands-on", "Hands-on"]])}</div>
      <label class="field"><span>What you already know (optional)</span><textarea rows="2" data-input="np" data-field="background" placeholder="e.g. I know Python and basic statistics">${esc(f.background)}</textarea></label>
      <p class="small muted" id="npCount" style="margin:0">${npCountText()}</p>
    </div>
    ${ai.ready ? `<button class="btn primary wide big" data-action="npGenerate">${icon("sparkle")} Generate with ${esc(ai.name)}</button><div class="or"><span>or use any AI app</span></div>` : ""}
    <div class="card">
      <div class="eyebrow">${icon("copy")} ${ai.ready ? "Copy and paste" : "Works with any AI app, free"}</div>
      <ol class="steps"><li><b>Copy the prompt.</b> It already includes your answers above.</li><li><b>Paste it</b> into ChatGPT, Gemini, Claude, Copilot or any other AI chat.</li><li><b>Copy the AI's whole reply</b> and paste it back here.</li></ol>
      <div class="row stretch"><button class="btn" data-action="npCopy">${icon("copy")} Copy prompt</button><button class="btn" data-action="npShare">${icon("share")} Send to app</button></div>
      <a class="btn dark wide" href="#/import" style="margin-top:10px">${icon("upload")} Paste the AI's reply</a>
      <details class="prompt-preview"><summary>See the prompt</summary><pre id="npPrompt">${esc(npPrompt())}</pre></details>
    </div>
    ${ai.ready ? "" : `<a class="card link-card" href="#/settings/ai"><span class="bubble b3">${icon("key")}</span><span class="lt"><b>Have an API key?</b><small>Add Gemini, OpenAI, Claude or OpenRouter to generate plans in one tap.</small></span>${icon("chev")}</a>`}`;
}

// ----- import -----
function viewImport() {
  const r = ui.importResult;
  if (r?.plan) return `${head({ title: "Preview", back: "#/learn" })}${planPreview(r)}`;
  const errs = r && !r.plan ? `<div class="card warn-card" id="importErrors"><div class="eyebrow">${icon("x")} The plan couldn't be loaded</div>
      <ul class="pts">${r.errors.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>
      <p class="small" style="margin:8px 0">Fix the text above, or send the AI a short message asking it to correct these problems.</p>
      <button class="btn sm" data-action="copyFix">${icon("copy")} Copy a fix-it message</button></div>` : "";
  return `${head({ title: "Import plan", back: "#/learn" })}
    <div class="card"><div class="eyebrow">${icon("upload")} Paste the AI's reply</div>
      <textarea id="importText" class="paste" rows="9" spellcheck="false" placeholder="Paste the whole reply here. Extra text around the JSON is fine.">${esc(ui.importText || "")}</textarea>
      <div class="row stretch"><button class="btn" data-action="pasteClip">${icon("copy")} Paste</button><button class="btn" data-action="importFile">${icon("upload")} Open file</button></div>
      <button class="btn primary wide" data-action="importCheck" style="margin-top:10px">Check and preview</button>
      <input type="file" id="planFile" accept="application/json,.json,text/plain,.txt" hidden></div>
    ${errs}
    <p class="small muted center">No reply yet? <a href="#/new-plan">Get the prompt</a> and paste it into any AI chat.</p>`;
}
function planPreview(r) {
  const p = r.plan;
  const s = planStats(p);
  return `<div class="card plan-preview"><div class="eyebrow ok">${icon("check")} Ready to import</div>
      <h2>${esc(p.title)}</h2>${p.summary ? `<p class="muted">${esc(p.summary)}</p>` : ""}
      <div class="mini-stats"><div><b>${s.modules}</b><small>modules</small></div><div><b>${s.lessons}</b><small>lessons</small></div><div><b>${s.quiz}</b><small>questions</small></div><div><b>${s.cards}</b><small>cards</small></div></div>
      <div class="small muted">${capFirst(p.level)} · about ${Math.max(1, Math.round(s.minutes / 60))} hours in total</div>
      <div class="mod-list">${p.modules.map((m, i) => `<div><span class="mnum">${i + 1}</span><b>${esc(m.title)}</b><small>${plural(m.lessons.length, "lesson")}</small></div>`).join("")}</div></div>
    ${r.warnings.length ? `<details class="card"><summary class="small">${plural(r.warnings.length, "small fix")} made while importing</summary><ul class="pts small">${r.warnings.slice(0, 40).map((w) => `<li>${esc(w)}</li>`).join("")}</ul></details>` : ""}
    <label class="check-line"><input type="checkbox" id="makeActive" checked> Show this plan on Home</label>
    <button class="btn primary wide big" data-action="importSave">${icon("plus")} Add to my tracks</button>
    <button class="btn wide" data-action="importEdit" style="margin-top:8px">Back to the text</button>`;
}

// ----- one plan -----
function projectBlock(plan, key, pr, label) {
  const st = plan.progress?.projects?.[key] || [];
  const done = pr.steps.filter((_, i) => st[i]).length;
  return `<div class="proj"><div class="row between"><div class="eyebrow" style="margin:0">${icon("box")} ${label}</div>${pr.steps.length ? `<span class="tag ${done === pr.steps.length ? "mint" : "lav"}">${done}/${pr.steps.length}</span>` : ""}</div>
    <h4>${esc(pr.title)}</h4>${pr.brief ? `<div class="small prose">${safeMd(pr.brief)}</div>` : ""}
    ${pr.steps.map((s, i) => `<div class="check" data-action="planStep" data-id="${plan.id}" data-key="${key}" data-i="${i}"><span class="tick sm ${st[i] ? "on" : ""}">${icon("check")}</span><span class="label">${safeMdInline(s)}</span></div>`).join("")}</div>`;
}
function viewTrack(id) {
  const plan = planById(id);
  if (!plan) return viewLearn();
  const c = planCounts(plan);
  const active = state.settings.activeTrack === plan.id;
  const nx = nextLesson(plan);
  const pace = planPace(plan);
  const openIdx = nx ? nx.mi : -1;
  const modules = plan.modules.map((m, mi) => {
    const done = m.lessons.filter((l) => lessonDone(plan, l.id)).length;
    return `<details class="card module" ${mi === openIdx ? "open" : ""}><summary><span class="mnum ${done === m.lessons.length ? "done" : ""}">${done === m.lessons.length ? icon("check") : mi + 1}</span><span class="mt"><b>${esc(m.title)}</b><small>${done}/${m.lessons.length} lessons</small></span>${icon("chev")}</summary>
      ${m.summary ? `<p class="small muted">${esc(m.summary)}</p>` : ""}
      <div class="lessons">${m.lessons.map((l) => `<a class="lesson-row ${lessonDone(plan, l.id) ? "done" : ""} ${nx && nx.l.id === l.id ? "next" : ""}" href="#/lesson/${plan.id}/${l.id}"><span class="tick sm ${lessonDone(plan, l.id) ? "on" : ""}">${icon("check")}</span><span class="lr"><b>${esc(l.title)}</b><small>${l.minutes} min${l.quiz.length ? ` · ${plural(l.quiz.length, "question")}` : ""}</small></span>${icon("chev")}</a>`).join("")}</div>
      ${m.project ? projectBlock(plan, m.id, m.project, "Module project") : ""}</details>`;
  }).join("");
  return `${head({ title: "Plan", back: "#/learn", right: `<button class="circle" data-action="planMenu" data-id="${plan.id}" aria-label="Plan options">${icon("more")}</button>` })}
    <div class="card track-head">
      <div class="row between"><span class="tag lav">${capFirst(plan.level)}</span><span class="tag ${pace.tone}">${pace.label}</span></div>
      <h2>${esc(plan.title)}</h2>${plan.summary ? `<p class="muted small">${esc(plan.summary)}</p>` : ""}
      <div class="progress-line">${bar(c.pct)}<b>${c.pct}%</b></div>
      <div class="small muted">${c.done} of ${c.total} lessons · ${plural(plan.modules.length, "module")} · ${plan.minutesPerDay} min a day</div>
      <div class="row stretch" style="margin-top:14px">${active ? "" : `<button class="btn" data-action="setActive" data-id="${plan.id}">Show on Home</button>`}${nx ? `<a class="btn primary" href="#/lesson/${plan.id}/${nx.l.id}">${icon("play")} ${c.done ? "Continue" : "Start"}</a>` : ""}</div>
    </div>
    ${plan.outcomes.length || plan.prerequisites.length ? `<details class="card"><summary class="eyebrow" style="margin:0">${icon("star")} What you'll be able to do</summary>
      <ul class="pts">${plan.outcomes.map((o) => `<li>${safeMdInline(o)}</li>`).join("")}</ul>
      ${plan.prerequisites.length ? `<div class="eyebrow" style="margin-top:10px">Before you start</div><ul class="pts small">${plan.prerequisites.map((o) => `<li>${safeMdInline(o)}</li>`).join("")}</ul>` : ""}</details>` : ""}
    ${modules}
    ${plan.capstone ? `<div class="card">${projectBlock(plan, "capstone", plan.capstone, "Capstone project")}</div>` : ""}`;
}

// ----- lesson player -----
function planResRow(r) {
  const [ic, verb, cls] = PLAN_RES[r.type] || PLAN_RES.article;
  const search = r.url.includes("youtube.com/results");
  return `<button class="res-row" data-action="openLink" data-url="${esc(r.url)}"><span class="bubble ${cls}">${icon(ic)}</span>
    <span class="rb"><b>${esc(r.title)}</b><small>${verb} · ${search ? "YouTube search" : esc(hostOf(r.url))}</small></span>${icon("chev")}</button>`;
}
// Worked solutions for a lesson's practice, each behind its own "Show solution" toggle so the
// learner tries first.
function solutionsCard(l, ids) {
  const sols = l.solutions || [];
  if (!sols.length) return "";
  const one = (s, i) => `<details class="solution">
      <summary><span class="sk ${s.kind}">${s.kind === "dsa" ? "DSA" : s.kind === "ml" ? "ML" : "Code"}</span><span class="st">${esc(s.title)}</span><span class="show">Show solution</span></summary>
      <div class="sol-body">
        ${s.approach ? `<div class="prose small">${safeMd(s.approach)}</div>` : ""}
        ${s.complexity ? `<p class="small"><b>Complexity:</b> ${esc(s.complexity)}</p>` : ""}
        ${s.code ? `<div class="code-wrap"><button class="btn sm copy-code" data-action="copySolution" ${ids} data-i="${i}">${icon("copy")} Copy</button><pre class="code"><code>${esc(s.code)}</code></pre></div>
        <button class="btn sm dark run-lab" data-action="solutionLab" ${ids} data-i="${i}">${icon("play")} Run in Code lab</button>` : ""}
        ${s.output ? `<div class="eyebrow">Expected output</div><pre class="code out"><code>${esc(s.output)}</code></pre>` : ""}
        ${s.url ? `<a class="small" href="${esc(s.url)}" data-ext="1">Open the problem</a>` : ""}
      </div></details>`;
  return `<div class="card"><div class="eyebrow">${icon("check")} Worked solutions</div>
    <p class="small muted">Try it yourself first. Open a solution when you're stuck or to compare.</p>
    ${sols.map(one).join("")}</div>`;
}
function viewLesson(pid, lid) {
  const plan = planById(pid);
  if (!plan) return viewLearn();
  const f = findLesson(plan, lid);
  if (!f) return viewTrack(pid);
  const { l, m } = f;
  const lp = lessonState(plan, lid);
  const step = ui.lessonStep[lid] || lp.step || "learn";
  const si = Math.max(0, LESSON_STEPS.findIndex(([k]) => k === step));
  const ids = `data-pid="${plan.id}" data-lid="${l.id}"`;
  const stepper = `<div class="stepper">${LESSON_STEPS.map(([k, label], i) => `<button class="${i === si ? "on" : ""} ${i < si ? "past" : ""}" data-action="lessonStep" ${ids} data-step="${k}"><i>${i < si ? icon("check") : i + 1}</i>${label}</button>`).join("")}</div>`;
  let body = "";
  if (step === "learn") {
    body = `${l.objectives.length ? `<div class="card"><div class="eyebrow">${icon("list")} By the end you can</div><ul class="pts">${l.objectives.map((o) => `<li>${safeMdInline(o)}</li>`).join("")}</ul></div>` : ""}
      <div class="card prose lesson-body">${l.content ? safeMd(l.content) : `<p class="muted">This lesson has no written explanation yet. Ask for one below, or start with the resources.</p>`}
        <button class="btn sm ai-btn" data-action="aiHelp" data-kind="explain" ${ids}>${icon("sparkle")} ${l.aiNotes ? "Explain it another way" : "Explain it more deeply"}</button></div>
      ${l.aiNotes ? `<div class="card prose ai-notes"><div class="eyebrow">${icon("sparkle")} Deeper explanation</div>${safeMd(l.aiNotes)}</div>` : ""}
      ${l.keyPoints.length ? `<div class="card focus-card"><div class="eyebrow">${icon("star")} Key points</div><ul class="pts">${l.keyPoints.map((k) => `<li>${safeMdInline(k)}</li>`).join("")}</ul></div>` : ""}
      ${l.resources.length ? `<div class="card"><div class="eyebrow">${icon("play")} Go deeper</div>${l.resources.map(planResRow).join("")}</div>` : ""}
      ${materialsCard("lesson", `${plan.id}:${l.id}`)}`;
  } else if (step === "practice") {
    const note = state.notes.find((n) => n.topicKey === `plan:${plan.id}:${l.id}`);
    body = `<div class="card"><div class="eyebrow">${icon("bolt")} Practice</div>
        <div class="prose">${l.practice ? safeMd(l.practice) : "<p>Explain today's idea in your own words, then apply it to one small example of your own.</p>"}</div>
        <div class="row stretch"><a class="btn" href="#/focus">${icon("timer")} Focus</a><button class="btn" data-action="lessonNote" ${ids}>${icon("note")} ${note ? "Open note" : "Note"}</button></div>
        <button class="btn wide primary lab-btn" data-action="labFor" data-ltype="lesson" data-lid="${plan.id}:${l.id}">${icon("code")} Practise in Code lab</button></div>
      ${solutionsCard(l, ids)}
      <div class="card"><div class="eyebrow">${icon("mic")} Explain it out loud</div>
        <p class="small muted">Teaching it back is the quickest way to find the gaps. Record a two-minute explanation.</p>
        <button class="btn wide" data-action="record" data-title="${esc(l.title)} explanation" data-ltype="lesson" data-lid="${plan.id}:${l.id}">${icon("mic")} Record an explanation</button></div>
      ${pagesCard("lesson", `${plan.id}:${l.id}`)}`;
  } else if (step === "quiz") {
    const answers = ui.lessonQuiz[l.id] || {};
    const answered = Object.keys(answers).length;
    const right = l.quiz.filter((q, qi) => answers[qi] === q.answer).length;
    body = `<div class="card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("bulb")} Check your understanding</div>${lp.quiz ? `<span class="tag lav">Best ${lp.quiz.best}/${lp.quiz.total}</span>` : ""}</div>
      ${l.quiz.length ? l.quiz.map((q, qi) => {
        const a = answers[qi];
        const done = a !== undefined;
        return `<div class="lq"><div class="lq-q"><span class="qn">${qi + 1}</span><div>${safeMdInline(q.q)}</div></div><div class="opts">${q.options.map((o, oi) => {
          const cls = done ? (oi === q.answer ? "right" : oi === a ? "wrong" : "dim") : "";
          const mark = done && oi === q.answer ? icon("check") : done && oi === a ? icon("x") : "ABCDEF"[oi];
          return `<button class="opt ${cls}" data-action="lqPick" ${ids} data-q="${qi}" data-i="${oi}" ${done ? "disabled" : ""}><span class="rd">${mark}</span><span class="tx">${safeMdInline(o)}</span></button>`;
        }).join("")}</div>
        ${done ? `<div class="why ${a === q.answer ? "ok" : ""}"><span class="bulb">${icon(a === q.answer ? "check" : "bulb")}</span><div><b>${a === q.answer ? "Right." : "Not quite."}</b> ${safeMdInline(q.explanation || "")}</div></div>` : ""}</div>`;
      }).join("") : `<p class="muted">This lesson has no questions yet.</p>`}
      ${answered && answered === l.quiz.length ? `<div class="quiz-score"><b>${right}/${l.quiz.length}</b> correct</div>` : ""}
      <div class="row stretch lq-actions">${answered ? `<button class="btn" data-action="lqReset" ${ids}>Try again</button>` : ""}<button class="btn" data-action="aiHelp" data-kind="quiz" ${ids}>${icon("sparkle")} More questions</button></div></div>`;
  } else {
    body = `<div class="card"><div class="eyebrow">${icon("star")} How well do you know it now?</div>
        <div class="conf5">${[1, 2, 3, 4, 5].map((v) => `<button class="${lp.conf === v ? "on" : ""}" data-action="lessonConf" ${ids} data-val="${v}">${v}</button>`).join("")}</div>
        <div class="row between small muted"><span>Still shaky</span><span>Could teach it</span></div></div>
      <div class="card"><div class="eyebrow">${icon("layers")} ${plural(l.flashcards.length, "flashcard")}</div>
        <p class="small muted">${l.flashcards.length ? "They join your review queue when you finish this lesson, and come back just before you'd forget them." : "Add a few flashcards so this lesson comes back for review."}</p>
        ${l.flashcards.slice(0, 3).map((c) => `<div class="fc-mini"><b>${safeMdInline(c.front)}</b><span>${safeMdInline(c.back)}</span></div>`).join("")}
        <button class="btn sm" data-action="aiHelp" data-kind="cards" ${ids}>${icon("sparkle")} ${l.flashcards.length ? "More flashcards" : "Make flashcards"}</button></div>
      <button class="btn ${lp.done ? "" : "primary"} wide big" data-action="lessonDone" ${ids}>${lp.done ? "Mark as not done" : `${icon("check")} Complete lesson`}</button>`;
  }
  const nav = `<div class="row stretch lesson-nav">${si > 0 ? `<button class="btn" data-action="lessonStep" ${ids} data-step="${LESSON_STEPS[si - 1][0]}">Back</button>` : ""}${si < LESSON_STEPS.length - 1 ? `<button class="btn dark" data-action="lessonStep" ${ids} data-step="${LESSON_STEPS[si + 1][0]}">Next: ${LESSON_STEPS[si + 1][1]} ${icon("arrow")}</button>` : ""}</div>`;
  const arrows = `${f.prev ? `<a class="circle" href="#/lesson/${plan.id}/${f.prev.l.id}" aria-label="Previous lesson" style="transform:scaleX(-1)">${icon("chev")}</a>` : ""}${f.next ? `<a class="circle" href="#/lesson/${plan.id}/${f.next.l.id}" aria-label="Next lesson">${icon("chev")}</a>` : ""}`;
  return `${head({ title: `Lesson ${f.index + 1} of ${f.count}`, back: `#/track/${plan.id}`, right: arrows })}
    <div class="lesson-title"><div class="eyebrow">${esc(m.title)}</div><h2>${esc(l.title)}</h2>
      <div class="meta-row"><span>${icon("timer")} ${l.minutes} min</span>${lp.done ? `<span class="tag mint">${icon("check")} Done</span>` : ""}</div></div>
    ${stepper}${body}${step === "reflect" ? "" : nav}`;
}

// ----- AI helper for one lesson -----
function openAiHelper(kind, pid, lid) {
  const plan = planById(pid);
  const f = plan && findLesson(plan, lid);
  if (!f) return;
  const prompt = kind === "explain" ? lessonExplainPrompt(plan, f.l) : kind === "quiz" ? lessonQuizPrompt(plan, f.l) : lessonCardsPrompt(plan, f.l);
  ui.helper = { kind, pid, lid, prompt };
  const ai = currentAi();
  const what = { explain: "a deeper explanation", quiz: "5 more quiz questions", cards: "6 more flashcards" }[kind];
  openSheet(`<h3 class="sheet-title">${icon("sparkle")} Get ${what}</h3>
    ${ai.ready ? `<button class="btn primary wide" data-action="helperRun">Ask ${esc(ai.name)}</button><div class="or"><span>or use any AI app</span></div>` : `<p class="small muted" style="margin-top:0">Copy the prompt into any AI chat, then paste its reply here.</p>`}
    <div class="row stretch"><button class="btn" data-action="helperCopy">${icon("copy")} Copy prompt</button><button class="btn" data-action="helperShare">${icon("share")} Send to app</button></div>
    <label class="field" style="margin-top:12px"><span>The AI's reply</span><textarea id="helperText" rows="5" spellcheck="false" placeholder="Paste the whole reply here"></textarea></label>
    <button class="btn dark wide" data-action="helperSave">Add to this lesson</button>`);
}
async function applyHelper(text) {
  const h = ui.helper;
  const plan = planById(h.pid);
  const f = plan && findLesson(plan, h.lid);
  if (!f) return;
  if (h.kind === "explain") {
    const t = String(text || "").trim();
    if (!t) throw new Error("Paste the AI's reply first.");
    f.l.aiNotes = t.slice(0, 20000);
  } else {
    const key = h.kind === "quiz" ? "quiz" : "flashcards";
    const r = parseExtras(String(text || ""), key);
    if (r.errors.length) throw new Error(r.errors[0]);
    f.l[key] = [...f.l[key], ...r.items].slice(0, 40);
  }
  await savePlan(plan);
  closeSheet();
  toast(h.kind === "explain" ? "Added to the lesson" : `Added ${h.kind === "quiz" ? "questions" : "flashcards"}`);
  render();
}

// ----- flashcard review -----
function viewReview() {
  if (!ui.review) ui.review = { queue: shuffle(dueCards(state.plans), Math.random), i: 0, flipped: false, right: 0 };
  const r = ui.review;
  const top = head({ title: "Review", back: "#/learn", right: r.queue.length && r.i < r.queue.length ? `<span class="tag lav">${r.i + 1} / ${r.queue.length}</span>` : "" });
  if (!r.queue.length) return `${top}<div class="empty">${scene("quiz")}<h3>Nothing to review right now</h3>
    <p>Finish lessons to add their flashcards. Each card comes back after 1, 2, 4, 8, 16 and 32 days as you keep remembering it.</p>
    <p class="small">${plural(masteredCount(state.plans), "card")} mastered so far.</p></div>`;
  if (r.i >= r.queue.length) return `${top}<div class="empty"><div class="art" style="width:180px;margin:0 auto">${mascot("cheer", true)}</div>
    <h3>Review done</h3><p>You remembered ${r.right} of ${r.queue.length}. The ones you missed come back tomorrow.</p>
    <a class="btn dark" href="#/today">Back to Home</a></div>`;
  const c = r.queue[r.i];
  return `${top}${bar((r.i / r.queue.length) * 100)}
    <div class="card flash ${r.flipped ? "flipped" : ""}" data-action="flip">
      <div class="eyebrow">${esc(c.planTitle)} · ${esc(c.lessonTitle)}</div>
      <div class="front">${safeMdInline(c.front)}</div>
      ${r.flipped ? `<div class="back">${safeMdInline(c.back)}</div>` : `<div class="hint small muted">Think of the answer, then tap</div>`}
    </div>
    ${r.flipped ? `<div class="row stretch"><button class="btn" data-action="grade" data-val="0">${icon("x")} Forgot</button><button class="btn primary" data-action="grade" data-val="1">${icon("check")} Remembered</button></div>`
      : `<button class="btn dark wide" data-action="flip">Show answer</button>`}`;
}

// ----- AI settings -----
function modelChips(sel, model) {
  return (ui.aiModelList[sel] || []).slice(0, 16).map((id) => `<button class="chip ${id === model ? "on" : ""}" data-action="aiModelPick" data-val="${esc(id)}">${esc(id)}</button>`).join("");
}
function viewAiSettings() {
  const sel = ui.aiProvider || state.settings.aiProvider || "gemini";
  const p = PROVIDERS[sel];
  const model = (state.settings.aiModels || {})[sel] || "";
  const saved = aiKeys[sel];
  const inUse = state.settings.aiProvider === sel;
  const status = (k) => (state.settings.aiProvider === k && currentAi().ready ? "In use" : aiKeys[k] || (k === "custom" && state.settings.aiBaseUrl) ? "Saved" : "Not set");
  return `${head({ title: "AI assistant", back: "#/settings" })}
    <div class="card intro-card"><div class="eyebrow">${icon("sparkle")} Bring your own AI</div>
      <p class="small" style="margin:0">Add an API key to make plans, deeper explanations, quiz questions and flashcards in one tap. Without a key, every AI feature still works by copy and paste with any AI chat app.</p></div>
    <div class="prov-grid">${Object.entries(PROVIDERS).map(([k, v]) => `<button class="prov ${k === sel ? "on" : ""}" data-action="aiPick" data-val="${k}"><b>${esc(v.short)}</b><small class="${status(k) === "Not set" ? "" : "set"}">${status(k)}</small></button>`).join("")}</div>
    <div class="card form">
      <h3>${esc(p.name)}</h3><p class="small muted">${esc(p.note)}</p>
      ${p.keyUrl ? `<button class="link-btn" data-action="openLink" data-url="${esc(p.keyUrl)}">${icon("key")} Get a ${esc(p.short)} key ${icon("chev")}</button>` : ""}
      ${p.needsBaseUrl ? `<label class="field"><span>Base URL</span><input id="aiBase" inputmode="url" autocapitalize="off" spellcheck="false" placeholder="https://api.groq.com/openai/v1" value="${esc(state.settings.aiBaseUrl || "")}"></label>` : ""}
      <label class="field"><span>API key</span><input id="aiKey" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${saved ? `Saved: ${esc(saved)}` : esc(p.keyHint)}"></label>
      <label class="field"><span>Model</span><input id="aiModel" list="aiModelList" autocapitalize="off" spellcheck="false" placeholder="${esc(p.defaultModel || "model id")}" value="${esc(model)}"><datalist id="aiModelList">${(ui.aiModelList[sel] || []).map((id) => `<option value="${esc(id)}">`).join("")}</datalist></label>
      <div class="chips wrap" id="modelChips">${modelChips(sel, model)}</div>
      <div class="row stretch"><button class="btn" data-action="aiLoadModels">Load models</button><button class="btn" data-action="aiTest">Test</button></div>
      <button class="btn primary wide" data-action="aiSave" style="margin-top:10px">${inUse ? "Save" : `Save and use ${esc(p.short)}`}</button>
      ${saved ? `<button class="btn wide ghost danger" data-action="aiRemove" style="margin-top:8px">Remove saved key</button>` : ""}
    </div>
    <div class="card"><div class="eyebrow">${icon("key")} Your key stays on this phone</div>
      <p class="small" style="margin:0">It's encrypted with the Android Keystore and never added to backups. Requests go straight from your phone to ${esc(p.short)}, and the provider bills usage to your key.</p></div>
    <div class="card"><div class="eyebrow">${icon("bulb")} Paying for ChatGPT, Gemini or Claude already?</div>
      <p class="small" style="margin:0">Chat subscriptions can't be connected to other apps; only API keys can. The copy-and-paste prompt works with your subscription instead, at no extra cost.</p></div>`;
}
async function aiFormConfig() {
  const sel = ui.aiProvider || state.settings.aiProvider || "gemini";
  const typed = $("#aiKey")?.value.trim();
  return {
    provider: sel,
    apiKey: typed || (await getKey(sel)),
    model: $("#aiModel")?.value.trim() || PROVIDERS[sel].defaultModel,
    baseUrl: $("#aiBase") ? $("#aiBase").value.trim() : state.settings.aiBaseUrl || "",
  };
}
async function withBusyButton(el, label, fn) {
  const html = el.innerHTML;
  el.disabled = true;
  el.textContent = label;
  try { return await fn(); } finally { if (el.isConnected) { el.disabled = false; el.innerHTML = html; } }
}

const planActions = {
  // new plan
  npSet(el) {
    const v = el.dataset.val;
    ui.newPlan[el.dataset.field] = /^\d+$/.test(v) ? Number(v) : v;
    el.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === el));
    const pre = $("#npPrompt");
    if (pre) pre.textContent = npPrompt();
    const cnt = $("#npCount");
    if (cnt) cnt.textContent = npCountText();
  },
  async npCopy() {
    if (!ui.newPlan.topic.trim()) return toast("Enter a topic first");
    toast((await copyText(npPrompt())) ? "Prompt copied. Paste it into any AI chat." : "Couldn't copy. Open “See the prompt” and copy it by hand.");
  },
  npShare() {
    if (!ui.newPlan.topic.trim()) return toast("Enter a topic first");
    return shareText(npPrompt(), `Learning plan: ${ui.newPlan.topic}`);
  },
  async npGenerate() {
    const f = ui.newPlan;
    if (!f.topic.trim()) return toast("Enter a topic first");
    try {
      const text = await runAi(`Writing your ${f.topic.trim()} plan…`, {
        system: "You design structured self-study courses and reply only with valid JSON.",
        prompt: npPrompt(),
        json: true,
        maxTokens: 48000,
      });
      if (text === null) return;
      ui.importText = text;
      ui.importResult = parsePlanText(text);
      ui.importSource = `ai:${state.settings.aiProvider}`;
      if (location.hash === "#/import") render(); else location.hash = "#/import";
    } catch (e) { toast(e.message || String(e)); }
  },
  aiCancel() { aiBusy = null; closeSheet(); toast("Cancelled"); },
  // import
  importCheck() {
    const text = $("#importText")?.value || "";
    ui.importText = text;
    ui.importResult = parsePlanText(text);
    ui.importSource ||= "paste";
    render();
    if (!ui.importResult.plan) $("#importErrors")?.scrollIntoView({ behavior: "smooth", block: "start" });
  },
  importEdit() { ui.importResult = null; render(); },
  importFile() { $("#planFile")?.click(); },
  async pasteClip() {
    try {
      const t = await navigator.clipboard.readText();
      if (!t) throw new Error("empty");
      $("#importText").value = t;
      ui.importText = t;
    } catch { toast("Long-press the box and choose Paste"); $("#importText")?.focus(); }
  },
  async copyFix() {
    const errs = ui.importResult?.errors || [];
    const msg = `Your JSON had these problems:\n${errs.map((e) => `- ${e}`).join("\n")}\nPlease send the complete corrected JSON object only, in the same format, with no other text.`;
    toast((await copyText(msg)) ? "Copied. Paste it into the same AI chat." : "Couldn't copy");
  },
  async importSave() {
    const r = ui.importResult;
    if (!r?.plan) return;
    const now = new Date().toISOString();
    const plan = { ...r.plan, id: uid(), source: ui.importSource || "paste", createdAt: now, updatedAt: now, progress: freshPlanProgress() };
    await db.put("plans", plan);
    state.plans.push(plan);
    if ($("#makeActive")?.checked) { state.settings.activeTrack = plan.id; await saveSettings(); }
    ui.importResult = null;
    ui.importText = "";
    ui.importSource = null;
    cheer();
    toast("Plan added");
    location.hash = `#/track/${plan.id}`;
  },
  copySolution(el) {
    const f = findLesson(planById(el.dataset.pid), el.dataset.lid);
    const s = f?.l.solutions?.[Number(el.dataset.i)];
    if (s?.code) copyText(s.code).then((ok) => toast(ok ? "Code copied" : "Couldn't copy"));
  },
  async addBuiltin(el) {
    const entry = BUILTIN_PLANS.find((e) => e.builtinId === el.dataset.bid);
    if (!entry) return;
    try {
      const plan = await installBuiltin(entry, await fetchBuiltin(entry));
      await saveSettings();
      cheer();
      toast("Plan added");
      location.hash = `#/track/${plan.id}`;
    } catch (e) { toast("Couldn't add the plan: " + (e.message || e)); }
  },
  // plan
  async setActive(el) {
    state.settings.activeTrack = el.dataset.id;
    await saveSettings();
    tap();
    toast(el.dataset.id === "roadmap" ? "Home shows the roadmap" : "Home shows this plan");
    render();
  },
  async planStep(el) {
    const plan = planById(el.dataset.id);
    plan.progress ||= freshPlanProgress();
    plan.progress.projects ||= {};
    const st = (plan.progress.projects[el.dataset.key] ||= []);
    const i = Number(el.dataset.i);
    st[i] = !st[i];
    if (st[i]) markActive();
    await savePlan(plan);
    await saveProgress();
    tap();
    render();
  },
  planMenu(el) {
    const p = planById(el.dataset.id);
    openSheet(`<h3 class="sheet-title">${esc(p.title)}</h3><div class="stack">
      <button class="btn wide" data-action="planExport" data-id="${p.id}">${icon("share")} Share plan file</button>
      ${state.settings.activeTrack === p.id ? `<button class="btn wide" data-action="setActive" data-id="roadmap">Show the roadmap on Home</button>` : ""}
      <button class="btn wide" data-action="planReset" data-id="${p.id}">Reset progress</button>
      <button class="btn wide ghost danger" data-action="planDelete" data-id="${p.id}">${icon("trash")} Delete plan</button>
      <button class="btn wide ghost" data-action="closeSheet">Cancel</button></div>`);
  },
  async planExport(el) {
    const p = planById(el.dataset.id);
    const slug = p.title.replace(/[^A-Za-z0-9 _-]/g, "").trim().replace(/\s+/g, "-").toLowerCase().slice(0, 50) || "plan";
    try { await shareFile(`${slug}.learnplan.json`, JSON.stringify(exportablePlan(p), null, 2), p.title); } catch (e) {
      if (!String(e.message || e).toLowerCase().includes("cancel")) toast("Couldn't share: " + (e.message || e));
    }
  },
  async planReset(el) {
    if (!confirm("Reset progress on this plan? Lessons, quiz scores and flashcard history start again.")) return;
    const p = planById(el.dataset.id);
    p.progress = freshPlanProgress();
    await savePlan(p);
    closeSheet();
    render();
  },
  async planDelete(el) {
    const p = planById(el.dataset.id);
    if (!confirm(`Delete “${p.title}” and its progress? This can't be undone.`)) return;
    await db.remove("plans", p.id);
    state.plans = state.plans.filter((x) => x.id !== p.id);
    if (p.builtinId) { state.settings.builtinPlans ||= {}; state.settings.builtinPlans[p.builtinId] = "removed"; await saveSettings(); }
    if (state.settings.activeTrack === p.id) { state.settings.activeTrack = "roadmap"; await saveSettings(); }
    closeSheet();
    location.hash = "#/learn";
  },
  // lesson
  async lessonStep(el) {
    const plan = planById(el.dataset.pid);
    ui.lessonStep[el.dataset.lid] = el.dataset.step;
    lessonProgress(plan, el.dataset.lid).step = el.dataset.step;
    savePlan(plan);
    render();
    window.scrollTo(0, 0);
  },
  async lqPick(el) {
    const plan = planById(el.dataset.pid);
    const { l } = findLesson(plan, el.dataset.lid);
    const answers = (ui.lessonQuiz[l.id] ||= {});
    answers[Number(el.dataset.q)] = Number(el.dataset.i);
    tap();
    if (Object.keys(answers).length === l.quiz.length) {
      const right = l.quiz.filter((q, qi) => answers[qi] === q.answer).length;
      const lp = lessonProgress(plan, l.id);
      const first = !lp.quiz;
      if (first) plan.progress.quizCorrect = (plan.progress.quizCorrect || 0) + right;
      lp.quiz = { score: right, total: l.quiz.length, best: Math.max(right, lp.quiz?.best || 0) };
      markActive();
      await savePlan(plan);
      await saveProgress();
      if (right === l.quiz.length) cheer();
      toast(`${right}/${l.quiz.length} correct${first && right ? ` · +${right * XP.quizCorrect} XP` : ""}`);
    }
    render();
  },
  lqReset(el) { ui.lessonQuiz[el.dataset.lid] = {}; render(); },
  async lessonConf(el) {
    const plan = planById(el.dataset.pid);
    lessonProgress(plan, el.dataset.lid).conf = Number(el.dataset.val);
    await savePlan(plan);
    tap();
    render();
  },
  async lessonDone(el) {
    const plan = planById(el.dataset.pid);
    const f = findLesson(plan, el.dataset.lid);
    const lp = lessonProgress(plan, f.l.id);
    if (lp.done) {
      lp.done = false;
      await savePlan(plan);
      return render();
    }
    lp.done = true;
    lp.doneAt = new Date().toISOString();
    markActive();
    addStudySeconds(f.l.minutes * 60);
    await savePlan(plan);
    await saveProgress();
    cheer();
    const c = planCounts(plan);
    if (c.done === c.total) { toast("Plan complete! 🎉"); location.hash = `#/track/${plan.id}`; return; }
    const moduleDone = f.m.lessons.every((l) => lessonDone(plan, l.id));
    toast(moduleDone ? `Module complete · +${XP.lesson} XP` : `Lesson complete · +${XP.lesson} XP`);
    const nx = nextLesson(plan);
    location.hash = nx ? `#/lesson/${plan.id}/${nx.l.id}` : `#/track/${plan.id}`;
  },
  lessonNote(el) {
    const plan = planById(el.dataset.pid);
    const { l } = findLesson(plan, el.dataset.lid);
    const key = `plan:${plan.id}:${l.id}`;
    const existing = state.notes.find((n) => n.topicKey === key);
    if (existing) { location.hash = `#/note/${existing.id}`; return; }
    const body = `In my own words:\n\n\nKey points:\n${l.keyPoints.map((k) => `- ${plain(k)}: `).join("\n")}\n\nStill unclear:\n`;
    newNote(null, body, `${plan.title}: ${l.title}`.slice(0, 90), key);
  },
  aiHelp(el) { openAiHelper(el.dataset.kind, el.dataset.pid, el.dataset.lid); },
  async helperCopy() { toast((await copyText(ui.helper.prompt)) ? "Prompt copied. Paste it into any AI chat." : "Couldn't copy"); },
  helperShare() { return shareText(ui.helper.prompt, "Study helper"); },
  async helperSave() {
    try { await applyHelper($("#helperText")?.value || ""); } catch (e) { toast(e.message); }
  },
  async helperRun() {
    const h = ui.helper;
    try {
      const text = await runAi("Asking your AI…", { prompt: h.prompt, json: h.kind !== "explain", maxTokens: 8000 });
      if (text === null) return;
      ui.helper = h;
      await applyHelper(text);
    } catch (e) { toast(e.message || String(e)); }
  },
  // review
  flip() { if (ui.review) { ui.review.flipped = true; tap(); render(); } },
  async grade(el) {
    const r = ui.review;
    const c = r.queue[r.i];
    const plan = planById(c.planId);
    const ok = el.dataset.val === "1";
    if (plan) { grade(plan, c.cardId, ok); await savePlan(plan); }
    markActive();
    await saveProgress();
    r.right += ok ? 1 : 0;
    r.i++;
    r.flipped = false;
    tap();
    render();
    if (r.i >= r.queue.length) cheer();
  },
  // settings
  async theme(el) { state.settings.theme = el.dataset.val; await saveSettings(); applyTheme(); render(); },
  async goal(el) { state.settings.dailyGoal = Number(el.dataset.val); await saveSettings(); render(); },
  aiPick(el) { ui.aiProvider = el.dataset.val; render(); },
  aiModelPick(el) {
    const input = $("#aiModel");
    if (input) input.value = el.dataset.val;
    document.querySelectorAll("#modelChips .chip").forEach((b) => b.classList.toggle("on", b === el));
  },
  async aiLoadModels(el) {
    const cfg = await aiFormConfig();
    await withBusyButton(el, "Loading…", async () => {
      try {
        const list = (await listModels(cfg)).sort((a, b) => b.localeCompare(a));
        ui.aiModelList[cfg.provider] = list;
        const dl = $("#aiModelList");
        if (dl) dl.innerHTML = list.map((id) => `<option value="${esc(id)}">`).join("");
        const ch = $("#modelChips");
        if (ch) ch.innerHTML = modelChips(cfg.provider, $("#aiModel")?.value.trim());
        toast(list.length ? `${plural(list.length, "model")} found` : "No models found");
      } catch (e) { toast(e.message || String(e)); }
    });
  },
  async aiTest(el) {
    const cfg = await aiFormConfig();
    await withBusyButton(el, "Testing…", async () => {
      try { const reply = await testConnection(cfg); toast(`Connected. ${PROVIDERS[cfg.provider].short} replied: “${reply}”`); } catch (e) { toast(e.message || String(e)); }
    });
  },
  async aiSave() {
    const sel = ui.aiProvider || state.settings.aiProvider || "gemini";
    const key = $("#aiKey")?.value.trim();
    try {
      if (key) { await setKey(sel, key); aiKeys[sel] = maskKey(key); }
      state.settings.aiModels = { ...(state.settings.aiModels || {}), [sel]: $("#aiModel")?.value.trim() || "" };
      if ($("#aiBase")) state.settings.aiBaseUrl = $("#aiBase").value.trim();
      if (!aiKeys[sel] && !(sel === "custom" && state.settings.aiBaseUrl)) return toast("Paste your API key first");
      state.settings.aiProvider = sel;
      await saveSettings();
      toast(`${PROVIDERS[sel].short} is ready`);
      render();
    } catch (e) { toast("Couldn't save the key: " + (e.message || e)); }
  },
  async aiRemove() {
    const sel = ui.aiProvider || state.settings.aiProvider;
    if (!confirm(`Remove the saved ${PROVIDERS[sel].short} key from this phone?`)) return;
    await removeKey(sel);
    delete aiKeys[sel];
    toast("Key removed");
    render();
  },
};

// ---------- handwritten notes ----------
// Photos of paper notes, gallery images and sketches, attached to a roadmap day, a lesson, or nothing.
const pageUrls = new Map();
const thumbsInFlight = new Set();
function pageThumbUrl(p) {
  const key = `${p._mt || 0}:${p.thumb ? 1 : 0}`;
  const hit = pageUrls.get(p.id);
  if (hit && hit.key === key) return hit.url;
  if (hit) URL.revokeObjectURL(hit.url);
  const src = p.thumb || p.blob;
  if (!src) return "";
  const url = URL.createObjectURL(src);
  pageUrls.set(p.id, { key, url });
  if (!p.thumb && p.blob) fillThumb(p);
  return url;
}
// Thumbnails are local only (not in backups or Drive), so pages that arrive by restore or sync get one made here.
async function fillThumb(p) {
  if (thumbsInFlight.has(p.id)) return;
  thumbsInFlight.add(p.id);
  try {
    p.thumb = await makeThumb(p.blob);
    await db.put("pages", p, undefined, { sync: true });
    document.querySelectorAll(`[data-pg="${p.id}"] img`).forEach((img) => { img.src = pageThumbUrl(p); });
  } catch { /* keep showing the full image */ } finally { thumbsInFlight.delete(p.id); }
}
function forgetPageUrl(id) {
  const hit = pageUrls.get(id);
  if (hit) URL.revokeObjectURL(hit.url);
  pageUrls.delete(id);
}
function pageLinkInfo(p) {
  if (p.linkType === "lesson") {
    const [pid, lid] = String(p.linkId || "").split(":");
    const plan = planById(pid);
    const f = plan && findLesson(plan, lid);
    return f ? { label: f.l.title, sub: plan.title, href: `#/lesson/${pid}/${lid}` } : { label: "A lesson that was removed", sub: "", href: "" };
  }
  if (p.linkType === "day") {
    const [n, day] = String(p.linkId || "").split(".");
    const row = WEEKS[Number(n) - 1]?.days.find((d) => d.day === day);
    return row ? { label: plain(row.topic), sub: `Week ${n} · ${DAY_NAMES[day] || day}`, href: `#/topic/${n}.${day}` } : { label: "Roadmap day", sub: "", href: "" };
  }
  return null;
}
const byCreated = (a, b) => String(a.createdAt).localeCompare(String(b.createdAt));
const pagesFor = (type, id) => state.pages.filter((p) => p.linkType === type && p.linkId === id).sort(byCreated);
// scope "at:<type>|<id>" is one lesson's or day's pages in order; "f:<filter>" is the gallery, newest first.
function scopedPages(scope) {
  if (scope.startsWith("at:")) { const [type, id] = scope.slice(3).split("|"); return pagesFor(type, id); }
  const f = scope.slice(2) || "all";
  return state.pages.filter((p) => f === "all" || (p.linkType || "none") === f).sort((a, b) => byCreated(b, a));
}
const pageName = (p) => p.title || `Page from ${new Date(p.createdAt).toLocaleDateString(undefined, { day: "numeric", month: "short" })}`;
function pageThumb(p, scope, extra = "") {
  return `<button class="pg-thumb" data-pg="${p.id}" data-action="pageOpen" data-id="${p.id}" data-scope="${esc(scope)}" aria-label="Open ${esc(pageName(p))}">
    <img src="${pageThumbUrl(p)}" alt="" loading="lazy" decoding="async">${extra}</button>`;
}
function addPageButtons(type, id) {
  const a = `data-ltype="${type}" data-lid="${esc(id)}"`;
  return `<div class="pg-add"><button class="btn sm" data-action="pageCamera" ${a}>${icon("camera")} Camera</button><button class="btn sm" data-action="pageGallery" ${a}>${icon("image")} Gallery</button><button class="btn sm" data-action="pageSketch" ${a}>${icon("pen")} Sketch</button></div>`;
}
function pagesCard(type, id) {
  const list = pagesFor(type, id);
  const scope = `at:${type}|${id}`;
  return `<div class="card pages-card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("pen")} Handwritten notes</div>${list.length ? `<span class="tag lav">${plural(list.length, "page")}</span>` : ""}</div>
    ${list.length ? `<div class="pg-strip">${list.map((p) => pageThumb(p, scope)).join("")}</div>`
      : `<p class="small muted" style="margin:8px 0 12px">Photograph your paper notes for this ${type === "lesson" ? "lesson" : "day"}, add them from your gallery, or write on a blank page.</p>`}
    ${addPageButtons(type, id)}</div>`;
}
function viewPages() {
  const f = ui.pagesFilter || "all";
  const count = (k) => state.pages.filter((p) => (p.linkType || "none") === k).length;
  const filters = [["all", "All", state.pages.length], ["day", "Roadmap days", count("day")], ["lesson", "Lessons", count("lesson")], ["none", "Loose pages", count("none")]]
    .filter(([k, , n]) => k === "all" || n);
  const list = scopedPages(`f:${f}`);
  const grid = list.map((p) => {
    const info = pageLinkInfo(p);
    return `<div class="pg-cell">${pageThumb(p, `f:${f}`)}<div class="pg-cap"><b>${esc(pageName(p))}</b><small>${info ? esc(info.label) : "Not attached"}</small></div></div>`;
  }).join("");
  return `${head({ title: "Handwritten", back: "#/library" })}
    <div class="card"><p class="small muted" style="margin:0 0 12px">Pages added here aren't attached to anything. To attach a page to a lesson or a roadmap day, add it from that lesson's Practice step or that day's page.</p>${addPageButtons("none", "")}</div>
    ${state.pages.length ? chips(filters, f, "pagesFilter") : ""}
    ${list.length ? `<div class="pg-grid">${grid}</div>`
      : `<div class="empty">${scene("notes")}<h3 style="color:var(--ink)">${state.pages.length ? "No pages here" : "Your handwritten notes"}</h3><p>${state.pages.length ? "Try another filter." : "Photos of your notebook, whiteboard snaps and quick sketches live here, next to what you were studying."}</p></div>`}`;
}

function pickPageImages(ctx, camera) {
  document.querySelectorAll(".pg-picker").forEach((x) => x.remove());
  const inp = document.createElement("input");
  inp.type = "file";
  inp.accept = "image/*";
  inp.className = "pg-picker";
  inp.hidden = true;
  if (camera) inp.setAttribute("capture", "environment");
  else inp.multiple = true;
  inp.addEventListener("change", () => {
    const files = [...(inp.files || [])];
    inp.remove();
    addPages(files, ctx, camera ? "camera" : "gallery");
  });
  document.body.appendChild(inp);
  inp.click();
}
async function addPages(files, ctx, source) {
  if (!files.length) return;
  if (files.length > 1) toast(`Adding ${files.length} pages…`);
  let added = 0;
  let failed = 0;
  for (const file of files) {
    try {
      const img = await processImage(file);
      const now = new Date().toISOString();
      const p = { id: uid(), title: "", linkType: ctx.type || "none", linkId: ctx.type === "none" ? "" : ctx.id || "", source, blobRev: uid(), createdAt: now, updatedAt: now, ...img };
      await db.put("pages", p);
      state.pages.push(p);
      added++;
    } catch { failed++; }
  }
  if (added) { markActive(); await saveProgress(); tap(); render(); }
  toast(failed ? `Added ${added}, couldn't read ${failed} ${failed === 1 ? "image" : "images"}` : added > 1 ? `Added ${added} pages` : `Page added · +${XP.page} XP`);
}

// ----- full-screen viewer with pinch zoom -----
let viewer = null;
function overlayEl(id, cls) {
  let el = document.getElementById(id);
  if (!el) { el = document.createElement("div"); el.id = id; el.className = cls; el.setAttribute("role", "dialog"); el.setAttribute("aria-modal", "true"); document.body.appendChild(el); }
  return el;
}
function pushOverlay(name) { try { history.pushState({ overlay: name }, ""); } catch {} }
function openViewer(id, scope) {
  const ids = scopedPages(scope).map((p) => p.id);
  if (!ids.includes(id)) return;
  viewer = { ids, i: ids.indexOf(id), scope, url: null };
  overlayEl("viewer", "viewer").hidden = false;
  document.body.classList.add("overlay-open");
  pushOverlay("viewer");
  renderViewer();
}
function closeViewer(fromHistory) {
  if (!viewer) return;
  if (viewer.url) URL.revokeObjectURL(viewer.url);
  viewer = null;
  const el = $("#viewer");
  if (el) { el.hidden = true; el.innerHTML = ""; }
  if (!$("#sketch") || $("#sketch").hidden) document.body.classList.remove("overlay-open");
  if (!fromHistory && history.state?.overlay === "viewer") history.back();
}
function renderViewer() {
  const el = $("#viewer");
  const p = viewer && state.pages.find((x) => x.id === viewer.ids[viewer.i]);
  if (!el || !p) return closeViewer();
  if (viewer.url) URL.revokeObjectURL(viewer.url);
  viewer.url = URL.createObjectURL(p.blob);
  const info = pageLinkInfo(p);
  const n = viewer.ids.length;
  el.innerHTML = `<div class="vw-top"><button class="circle sm" data-action="viewerClose" aria-label="Close">${icon("x")}</button>
      <div class="vw-title"><b>${esc(pageName(p))}</b><small>${n > 1 ? `${viewer.i + 1} of ${n}` : ""}${n > 1 && info ? " · " : ""}${info ? esc(info.sub || info.label) : ""}</small></div>
      <button class="circle sm" data-action="pageShare" data-id="${p.id}" aria-label="Share page">${icon("share")}</button></div>
    <div class="vw-stage" id="vwStage"><img id="vwImg" src="${viewer.url}" alt="${esc(pageName(p))}" draggable="false"></div>
    ${n > 1 ? `<button class="circle vw-nav prev" data-action="viewerStep" data-dir="-1" aria-label="Previous page" ${viewer.i === 0 ? "disabled" : ""}>${icon("chev")}</button>
      <button class="circle vw-nav next" data-action="viewerStep" data-dir="1" aria-label="Next page" ${viewer.i === n - 1 ? "disabled" : ""}>${icon("chev")}</button>` : ""}
    <div class="vw-bar">
      <button data-action="pageRotate" data-id="${p.id}">${icon("rotate")}<span>Rotate</span></button>
      <button data-action="pageRename" data-id="${p.id}">${icon("edit")}<span>Rename</span></button>
      ${info?.href ? `<button data-action="pageGoto" data-href="${info.href}">${icon("arrow")}<span>${p.linkType === "lesson" ? "Lesson" : "Day"}</span></button>` : ""}
      <button class="danger" data-action="pageDelete" data-id="${p.id}">${icon("trash")}<span>Delete</span></button></div>`;
  bindZoom($("#vwStage"), $("#vwImg"));
}
function bindZoom(stage, img) {
  const t = { s: 1, x: 0, y: 0 };
  const pts = new Map();
  let g = null;
  let lastTap = 0;
  const apply = (anim) => {
    const r = stage.getBoundingClientRect();
    const maxX = ((t.s - 1) * r.width) / 2;
    const maxY = ((t.s - 1) * r.height) / 2;
    if (t.s <= 1) { t.s = 1; if (!g || g.mode !== "swipe") { t.x = 0; t.y = 0; } } else { t.x = Math.max(-maxX, Math.min(maxX, t.x)); t.y = Math.max(-maxY, Math.min(maxY, t.y)); }
    img.style.transition = anim ? "transform .2s ease-out" : "none";
    img.style.transform = `translate(${t.x}px, ${t.y}px) scale(${t.s})`;
  };
  const mid = () => { const [a, b] = [...pts.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, d: Math.hypot(a.x - b.x, a.y - b.y) || 1 }; };
  stage.addEventListener("pointerdown", (e) => {
    stage.setPointerCapture(e.pointerId);
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 1) g = { mode: t.s > 1 ? "pan" : "swipe", sx: e.clientX, sy: e.clientY, x: t.x, y: t.y, at: Date.now(), moved: false };
    else if (pts.size === 2) { const m = mid(); g = { mode: "pinch", m, s: t.s, x: t.x, y: t.y, moved: true }; }
  });
  stage.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId) || !g) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (g.mode === "pinch" && pts.size >= 2) {
      const m = mid();
      t.s = Math.max(1, Math.min(6, (g.s * m.d) / g.m.d));
      t.x = g.x + (m.x - g.m.x);
      t.y = g.y + (m.y - g.m.y);
      apply(false);
    } else if (pts.size === 1) {
      const dx = e.clientX - g.sx;
      const dy = e.clientY - g.sy;
      if (Math.abs(dx) + Math.abs(dy) > 8) g.moved = true;
      if (g.mode === "pan") { t.x = g.x + dx; t.y = g.y + dy; apply(false); }
      else if (g.mode === "swipe" && viewer.ids.length > 1) { t.x = dx * 0.6; apply(false); }
    }
  });
  const up = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    if (!g) return;
    if (g.mode === "pinch") { if (pts.size === 0) { g = null; apply(true); } return; }
    const dx = e.clientX - g.sx;
    const dy = e.clientY - g.sy;
    const mode = g.mode;
    const moved = g.moved;
    g = null;
    if (mode === "swipe" && Math.abs(dx) > 70 && Math.abs(dy) < 90) {
      const dir = dx < 0 ? 1 : -1;
      if (viewer.i + dir >= 0 && viewer.i + dir < viewer.ids.length) { viewer.i += dir; return renderViewer(); }
    }
    if (!moved && Date.now() - lastTap < 300) {
      // double tap: zoom in around the tapped spot, or back out
      lastTap = 0;
      if (t.s > 1) { t.s = 1; t.x = 0; t.y = 0; } else {
        const r = stage.getBoundingClientRect();
        t.s = 2.5;
        t.x = -(e.clientX - (r.left + r.width / 2)) * 1.5;
        t.y = -(e.clientY - (r.top + r.height / 2)) * 1.5;
      }
      return apply(true);
    }
    if (!moved) lastTap = Date.now();
    apply(true);
  };
  stage.addEventListener("pointerup", up);
  stage.addEventListener("pointercancel", up);
}

// ----- sketch pad -----
let sketch = null;
const INKS = [["#111827", "Black"], ["#2563eb", "Blue"], ["#dc2626", "Red"], ["#059669", "Green"]];
function openSketch(ctx) {
  const el = overlayEl("sketch", "sketch");
  el.hidden = false;
  document.body.classList.add("overlay-open");
  el.innerHTML = `<div class="sk-top"><button class="btn sm ghost" data-action="sketchClose">Cancel</button><b>New page</b><button class="btn sm dark" data-action="sketchSave">Save</button></div>
    <div class="sk-tools">
      ${INKS.map(([c, name], i) => `<button class="sk-ink ${i === 0 ? "on" : ""}" data-action="sketchInk" data-color="${c}" aria-label="${name} pen" style="--ink-c:${c}"></button>`).join("")}
      <button class="sk-tool" data-action="sketchWidth" aria-label="Line thickness"><span class="sk-w" id="skW"></span></button>
      <button class="sk-tool" data-action="sketchEraser" id="skEraser" aria-label="Eraser" aria-pressed="false">${icon("eraser")}</button>
      <span class="sk-gap"></span>
      <button class="sk-tool" data-action="sketchUndo" aria-label="Undo">${icon("undo")}</button>
      <button class="sk-tool" data-action="sketchClear" aria-label="Clear page">${icon("trash")}</button></div>
    <div class="sk-paper"><canvas id="skCanvas"></canvas></div>`;
  sketch = { ctx, pad: sketchPad($("#skCanvas")), width: 3 };
  pushOverlay("sketch");
}
function closeSketch(fromHistory) {
  if (!sketch) return;
  sketch = null;
  const el = $("#sketch");
  if (el) { el.hidden = true; el.innerHTML = ""; }
  if (!viewer) document.body.classList.remove("overlay-open");
  if (!fromHistory && history.state?.overlay === "sketch") history.back();
}
window.addEventListener("resize", () => { if (sketch) sketch.pad.resize(); });
window.addEventListener("popstate", () => {
  const o = history.state?.overlay;
  if (viewer && o !== "viewer") closeViewer(true);
  if (sketch && o !== "sketch") {
    if (!sketch.pad.isEmpty() && !confirm("Discard this sketch?")) return pushOverlay("sketch");
    closeSketch(true);
  }
});

const pageActions = {
  pageCamera(el) { pickPageImages({ type: el.dataset.ltype, id: el.dataset.lid }, true); },
  pageGallery(el) { pickPageImages({ type: el.dataset.ltype, id: el.dataset.lid }, false); },
  pageSketch(el) { openSketch({ type: el.dataset.ltype, id: el.dataset.lid }); },
  pagesFilter(el) { ui.pagesFilter = el.dataset.val; render(); },
  pageOpen(el) { openViewer(el.dataset.id, el.dataset.scope); },
  viewerClose() { closeViewer(); },
  viewerStep(el) {
    const i = viewer.i + Number(el.dataset.dir);
    if (i >= 0 && i < viewer.ids.length) { viewer.i = i; renderViewer(); }
  },
  pageGoto(el) { const href = el.dataset.href; closeViewer(); setTimeout(() => { location.hash = href; }, 0); },
  async pageRotate(el) {
    const p = state.pages.find((x) => x.id === el.dataset.id);
    if (!p || el.dataset.busy) return;
    el.dataset.busy = "1";
    try {
      Object.assign(p, await rotateImage(p.blob), { updatedAt: new Date().toISOString(), blobRev: uid() });
      await db.put("pages", p);
      forgetPageUrl(p.id);
      renderViewer();
      render();
    } catch (e) { toast("Couldn't rotate: " + e.message); delete el.dataset.busy; }
  },
  async pageRename(el) {
    const p = state.pages.find((x) => x.id === el.dataset.id);
    if (!p) return;
    const name = prompt("Name this page", p.title || "");
    if (name === null) return;
    p.title = name.trim().slice(0, 80);
    p.updatedAt = new Date().toISOString();
    await db.put("pages", p);
    renderViewer();
    render();
  },
  async pageShare(el) {
    const p = state.pages.find((x) => x.id === el.dataset.id);
    if (!p) return;
    const base = (p.title || "handwritten-note").replace(/[^\w-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "handwritten-note";
    try { await shareBlob(`${base}.jpg`, p.blob, pageName(p)); } catch (e) { if (!/cancel/i.test(e.message || "")) toast("Couldn't share: " + e.message); }
  },
  async pageDelete(el) {
    const p = state.pages.find((x) => x.id === el.dataset.id);
    if (!p || !confirm("Delete this page? This can't be undone.")) return;
    await db.remove("pages", p.id);
    state.pages = state.pages.filter((x) => x.id !== p.id);
    forgetPageUrl(p.id);
    viewer.ids = viewer.ids.filter((id) => id !== p.id);
    viewer.i = Math.min(viewer.i, viewer.ids.length - 1);
    toast("Page deleted");
    if (viewer.ids.length) renderViewer(); else closeViewer();
    render();
  },
  sketchClose() {
    if (sketch && !sketch.pad.isEmpty() && !confirm("Discard this sketch?")) return;
    closeSketch();
  },
  async sketchSave(el) {
    if (!sketch) return;
    if (sketch.pad.isEmpty()) return toast("Write or draw something first");
    el.disabled = true;
    const { ctx } = sketch;
    const blob = await sketch.pad.toBlob();
    closeSketch();
    await addPages([blob], ctx, "sketch");
  },
  sketchInk(el) {
    document.querySelectorAll(".sk-ink").forEach((b) => b.classList.toggle("on", b === el));
    $("#skEraser")?.classList.remove("on");
    $("#skEraser")?.setAttribute("aria-pressed", "false");
    sketch.pad.setTool({ color: el.dataset.color, eraser: false });
  },
  sketchWidth() {
    sketch.width = sketch.width === 3 ? 6 : sketch.width === 6 ? 1.6 : 3;
    $("#skW").style.setProperty("--w", `${Math.max(3, sketch.width * 2)}px`);
    sketch.pad.setTool({ width: sketch.width });
  },
  sketchEraser(el) {
    const on = !el.classList.contains("on");
    el.classList.toggle("on", on);
    el.setAttribute("aria-pressed", String(on));
    sketch.pad.setTool({ eraser: on });
  },
  sketchUndo() { sketch?.pad.undo(); },
  sketchClear() { if (sketch && !sketch.pad.isEmpty() && confirm("Clear the whole page?")) sketch.pad.clear(); },
};

// ---------- Google Drive sync ----------
let syncInfo = {};
let syncTimer = null;
const editing = () => !!document.activeElement?.matches?.("input, textarea, select, [contenteditable]");
async function refreshSyncInfo() { syncInfo = await syncState(); }
function agoText(ms) {
  const s = Math.round((Date.now() - ms) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return fmtDateTime(new Date(ms).toISOString());
}
function scheduleSync(delay = 15000) {
  if (!syncInfo.connected || !driveAvailable()) return;
  clearTimeout(syncTimer);
  syncTimer = setTimeout(() => runSync("auto"), delay);
}
async function runSync(reason) {
  clearTimeout(syncTimer);
  syncTimer = null;
  try {
    const r = await syncNow(reason);
    await refreshSyncInfo();
    if (r && !r.skipped && (r.applied || r.firstSync)) { await load(); applyTheme(); }
    if (!editing() && !mediaPlaying() && !labRunning()) render();
    if (r?.conflicts) toast(r.conflicts === 1 ? "A note changed on two phones, so both versions are kept" : `${r.conflicts} notes changed on two phones, so both versions are kept`);
    else if (reason === "manual") toast(r?.waiting ? "Synced. Some pages from another phone are still uploading." : "Synced with Google Drive");
    return r;
  } catch (e) {
    await refreshSyncInfo();
    if (location.hash === "#/settings" && !editing()) render();
    if (reason === "manual" || reason === "connect") throw e;
    return null;
  }
}
onSyncStatus((s) => {
  const el = $("#syncLine");
  if (el && (s.running || s.connecting)) { el.textContent = s.phase || "Syncing…"; el.classList.remove("err"); }
});
db.onChange(() => scheduleSync());

let signInfo = null;
const SIGN_IN_PROBLEMS = ["SETUP_NEEDED", "CANCELLED", "SIGN_IN_FAILED", "NO_TOKEN", "NEEDS_SIGN_IN"];
function driveSetupHelpWeb(open) {
  const si = signInfo || {};
  const origin = si.origin || location.origin;
  return `<details class="setup-box" ${open ? "open" : ""}><summary>Google Cloud setup details</summary>
    <p class="small">In the web version, Google signs you in with a <b>Web application</b> OAuth client (the Android client doesn't work here). In Google Cloud: Credentials, Create credentials, OAuth client ID, type Web application, and add this site under Authorized JavaScript origins. The Drive API and the test users are the same as for the Android app.</p>
    <div class="kv"><span>This site's origin</span><code>${esc(origin)}</code></div>
    <button class="btn sm" data-action="copyText" data-v="${esc(origin)}">${icon("copy")} Copy origin</button>
    <label class="field" style="margin-top:12px"><span>Web client ID</span><input class="input mono" placeholder="1234-abc.apps.googleusercontent.com" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc(state.settings.driveWebClientId || "")}" data-input="setting" data-field="driveWebClientId"></label>
    <p class="small muted" style="margin:6px 0 0">${si.clientId && !state.settings.driveWebClientId ? "This site already has a client ID built in. Paste one here only to use a different one." : "Paste the client ID here, or set it once for the whole site as described in the README."} Client IDs aren't secret.</p>
  </details>`;
}
function driveSetupHelp(open) {
  if (driveIsWeb()) return driveSetupHelpWeb(open);
  const si = signInfo || {};
  const sha = (si.sha1 || [])[0] || "";
  const debug = si.debugKey
    ? `<div class="sync-warn">${icon("x")}<span><b>This copy of the app is signed with a temporary key that changes with every build</b>, so Google can't recognise it and sign-in stops after you pick your account. Set up a permanent signing key first (step 1 in the app's README, under Google Drive sync setup), install that build, then register its SHA-1 below.</span></div>` : "";
  return `${debug}<details class="setup-box" ${open || si.debugKey ? "open" : ""}><summary>Google Cloud setup details</summary>
    <p class="small">Google lets this app sign in only when your Google Cloud project has an <b>Android</b> OAuth client with exactly these values, the Google Drive API turned on, and your account added as a test user (or the app published).</p>
    <div class="kv"><span>Package name</span><code>${esc(si.packageName || "com.akash.roadmaptracker")}</code></div>
    <div class="kv"><span>SHA-1 of this install</span><code>${esc(sha || "Not available")}</code></div>
    ${sha ? `<button class="btn sm" data-action="copySha" data-v="${esc(sha)}">${icon("copy")} Copy SHA-1</button>` : ""}
  </details>`;
}
function driveCard() {
  if (!driveAvailable()) {
    return `<div class="card sync-card"><div class="sync-head"><span class="sync-ic">${icon("drive")}</span><div><h3>Google Drive sync</h3>
      <p class="small muted" style="margin:0">Sync works in the Android app. Here, use a backup file.</p></div></div></div>`;
  }
  if (!signInfo) signingInfo().then((v) => { signInfo = v; if (location.hash === "#/settings" && !editing()) render(); });
  if (driveIsWeb()) preloadWebSignIn();
  const s = syncInfo;
  const st = syncStatus();
  const problem = SIGN_IN_PROBLEMS.includes(s.lastErrorCode) || String(s.lastErrorCode || "").startsWith("API_");
  const errBox = s.lastError && (problem || !s.connected)
    ? `<div class="sync-warn">${icon("x")}<span>${esc(s.lastErrorCode === "CANCELLED" && !driveIsWeb() ? "Google sign-in closed before Drive was connected. If it closed by itself after you picked your account, Google doesn't recognise this build yet: check the setup details below." : s.lastError)}</span></div>` : "";
  if (!s.connected) {
    return `<div class="card sync-card"><div class="sync-head"><span class="sync-ic">${icon("drive")}</span><div><h3>Google Drive sync</h3>
      <p class="small muted" style="margin:0">Keeps your progress, notes, handwritten pages, plans, recordings, materials and code in a <b>Roadmap Tracker</b> folder in your Drive, and in step on your phone and the web version.</p></div></div>
      ${errBox}
      ${st.connecting ? `<p class="sync-line" id="syncLine" role="status">${esc(st.phase || "Waiting for Google sign-in…")}</p>` : ""}
      <button class="btn dark wide" data-action="driveConnect" ${st.connecting ? "disabled" : ""}>${icon("drive")} Connect Google Drive</button>
      <p class="small muted" style="margin:10px 0">The app can see only the files it makes in that folder, nothing else in your Drive.</p>
      ${driveSetupHelp(!!errBox || (driveIsWeb() && signInfo && !signInfo.clientId))}</div>`;
  }
  const err = !st.running && s.lastError;
  const line = st.running ? st.phase || "Syncing…" : err ? s.lastError : s.lastSync ? `Synced ${agoText(s.lastSync)}` : "Not synced yet";
  return `<div class="card sync-card"><div class="sync-head"><span class="sync-ic on">${icon("drive")}</span><div><h3>Google Drive sync</h3>
      <p class="small muted" style="margin:0">${s.email ? `${esc(s.email)} · ` : ""}folder <b>Roadmap Tracker</b></p></div></div>
    <p class="sync-line ${err ? "err" : ""}" id="syncLine" role="status">${esc(line)}</p>
    ${s.waiting ? `<p class="small muted">${plural(s.waiting, "file")} from another device ${s.waiting === 1 ? "is" : "are"} still on the way.</p>` : ""}
    <div class="row stretch"><button class="btn dark" data-action="driveSync" ${st.running ? "disabled" : ""}>${icon("sync")} Sync now</button><button class="btn" data-action="driveDisconnect">Disconnect</button></div>
    <p class="small muted" style="margin:10px 0 0">Syncs when you open the app and shortly after each change.${driveIsWeb() ? " In a browser, Google asks you to sign in again after about an hour; Sync now does that." : ""}</p>
    ${problem ? driveSetupHelp(true) : ""}</div>`;
}
// ---------- your materials (videos, documents, links attached to a day or lesson) ----------
const fileUrls = new Map();
function fileUrl(f) {
  if (!f?.blob) return "";
  let u = fileUrls.get(f.id);
  if (!u) { u = URL.createObjectURL(f.blob); fileUrls.set(f.id, u); }
  return u;
}
const topicKeyFor = (type, id) => (type === "lesson" ? `plan:${id}` : id);
const materialsFor = (type, id) => state.files.filter((f) => f.linkType === type && f.linkId === id)
  .sort((a, b) => (a.createdAt || "").localeCompare(b.createdAt || ""));
const linkedNotes = (type, id) => state.notes.filter((n) => n.topicKey === topicKeyFor(type, id));
function topicLink(type, id) {
  if (type === "day") {
    const [n, day] = id.split(".");
    const row = WEEKS[Number(n) - 1]?.days.find((d) => d.day === day);
    return row ? { text: `Week ${n} · ${day}: ${plain(row.topic).split(/[;.]/)[0].slice(0, 60)}`, href: TOPICS[id] ? `#/topic/${id}` : `#/week/${n}` } : null;
  }
  if (type === "lesson") {
    const [pid, lid] = id.split(":");
    const plan = planById(pid);
    const f = plan && findLesson(plan, lid);
    return f ? { text: `${plan.title} · ${f.l.title}`, href: `#/lesson/${pid}/${lid}` } : null;
  }
  return null;
}
function materialSub(f) {
  const k = KINDS[f.kind] || KINDS.other;
  const where = f.stored ? (f.size ? fmtSize(f.size) : "") : f.url ? hostOf(f.url) : "";
  const missing = f.stored && !f.blob ? (f.localOnly ? "on another device" : "not on this device yet") : "";
  return [k.label, where, f.marks?.length ? plural(f.marks.length, "bookmark") : "", missing].filter(Boolean).join(" · ");
}
function materialRow(f) {
  const k = KINDS[f.kind] || KINDS.other;
  return `<a class="res-row" href="#/file/${f.id}"><span class="bubble ${k.cls}">${icon(k.icon)}</span>
    <span class="rb"><b>${esc(f.title)}</b><small>${esc(materialSub(f))}</small></span>${icon("chev")}</a>`;
}
const noteRow = (n) => `<a class="res-row" href="#/note/${n.id}"><span class="bubble b2">${icon("note")}</span>
  <span class="rb"><b>${esc(n.title || "Untitled note")}</b><small>Note${n.body ? ` · ${esc(n.body.replace(/\s+/g, " ").slice(0, 70))}` : ""}</small></span>${icon("chev")}</a>`;
function materialsCard(type, id) {
  const list = materialsFor(type, id);
  const notes = linkedNotes(type, id);
  const a = `data-ltype="${type}" data-lid="${esc(id)}"`;
  const n = list.length + notes.length;
  return `<div class="card mat-card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("layers")} Your materials</div>${n ? `<span class="tag lav">${n}</span>` : ""}</div>
    ${n ? `<div class="mat-list">${list.map(materialRow).join("")}${notes.map(noteRow).join("")}</div>`
      : `<p class="small muted" style="margin:8px 0 12px">Keep your own videos, YouTube links, PDFs, slides, articles and notes for this ${type === "lesson" ? "lesson" : "day"} here.</p>`}
    <div class="pg-add"><button class="btn sm" data-action="matLink" ${a}>${icon("link")} Link</button><button class="btn sm" data-action="matUpload" ${a}>${icon("upload")} File</button><button class="btn sm" data-action="matNote" ${a}>${icon("note")} Note</button></div></div>`;
}
function viewMaterials() {
  const f = ui.matFilter || "all";
  const kinds = Object.keys(KINDS).filter((k) => state.files.some((x) => x.kind === k));
  const filters = [["all", "All", state.files.length], ...kinds.map((k) => [k, KINDS[k].label, state.files.filter((x) => x.kind === k).length])];
  const list = state.files.filter((x) => f === "all" || x.kind === f).sort((a, b) => (b.updatedAt || b.createdAt || "").localeCompare(a.updatedAt || a.createdAt || ""));
  const groups = new Map();
  for (const x of list) {
    const l = topicLink(x.linkType, x.linkId);
    const key = l ? l.text : "Not linked to a topic";
    if (!groups.has(key)) groups.set(key, { l, items: [] });
    groups.get(key).items.push(x);
  }
  return `${head({ title: "Your materials", back: "#/learn", right: `<a class="circle" href="#/search" aria-label="Search">${icon("search")}</a>` })}
    <div class="card"><p class="small muted" style="margin-top:0">Videos, YouTube links, PDFs, slides and articles you collect. Add them here, or from a roadmap day or a lesson so they sit next to it.</p>
      <div class="pg-add"><button class="btn sm" data-action="matLink">${icon("link")} Add a link</button><button class="btn sm" data-action="matUpload">${icon("upload")} Add a file</button></div></div>
    ${state.files.length ? chips(filters, f, "matFilter") : ""}
    ${list.length ? [...groups.entries()].map(([name, g]) => `<div class="section-title">${g.l ? `<a href="${g.l.href}">${esc(name)}</a>` : esc(name)}</div><div class="card mat-list">${g.items.map(materialRow).join("")}</div>`).join("")
      : `<div class="empty">${scene("notes")}<h3 style="color:var(--ink)">Nothing here yet</h3><p>Add a YouTube lecture, a PDF of slides or an article you want to come back to.</p></div>`}`;
}

// The file viewer: plays videos with bookmarks, shows PDFs, images, text and code.
function viewFile(id) {
  const f = state.files.find((x) => x.id === id);
  if (!f) return viewMaterials();
  const link = topicLink(f.linkType, f.linkId);
  const back = link?.href || "#/materials";
  const url = fileUrl(f);
  const media = ["youtube", "video", "audio"].includes(f.kind) && (!f.stored || f.blob);
  let body = "";
  if (f.stored && !f.blob) {
    body = `<div class="card empty-file">${icon("cloud")}<p>${f.localOnly ? "This file is bigger than 200 MB, so it stays on the device where you added it and doesn't go to Google Drive."
      : syncInfo.connected ? "This file hasn't arrived on this device yet. It comes with the next Google Drive sync." : "This file isn't on this device. Connect Google Drive on both devices to bring it over, or add it again."}</p></div>`;
  } else if (f.kind === "youtube") {
    const vid = youtubeId(f.url);
    body = `<div class="player yt"><div id="ytPlayer" data-vid="${esc(vid)}" data-start="${youtubeStart(f.url)}"></div></div>`;
  } else if (f.kind === "video") {
    body = `<div class="player"><video id="matMedia" src="${esc(f.stored ? url : f.url)}" controls playsinline preload="metadata"></video></div>`;
  } else if (f.kind === "audio") {
    body = `<div class="card"><audio id="matMedia" src="${esc(url)}" controls preload="metadata" style="width:100%"></audio></div>`;
  } else if (f.kind === "image") {
    body = `<div class="card mat-img"><img src="${esc(url)}" alt="${esc(f.title)}"></div>`;
  } else if (f.kind === "pdf" && f.stored && !native()) {
    body = `<div class="pdf-wrap"><iframe class="pdf-frame" src="${esc(url)}" title="${esc(f.title)}"></iframe></div>
      <p class="small muted">If the PDF doesn't show here (some phone browsers can't), use Open in a new tab.</p>`;
  } else if (f.kind === "text" || f.kind === "code") {
    body = `<div class="card"><div id="matText" class="${extOf(f.name) === "md" || extOf(f.name) === "markdown" ? "prose" : ""}" data-id="${f.id}"><p class="muted">Loading…</p></div></div>`;
  } else if (!f.stored) {
    body = `<div class="card link-preview"><span class="bubble b3">${icon("link")}</span><div><b>${esc(hostOf(f.url))}</b><div class="small muted break">${esc(f.url)}</div></div></div>`;
  } else {
    body = `<div class="card empty-file">${icon("note")}<p>${esc(f.name || f.title)} · ${fmtSize(f.size)}<br>${native() ? "Open it in another app on this phone." : "This browser can't show this kind of file. Download it to open it."}</p></div>`;
  }
  const ids = `data-id="${f.id}"`;
  const buttons = [
    f.kind === "youtube" ? `<button class="btn" data-action="openLink" data-url="${esc(f.url)}">${icon("play")} Open on YouTube</button>` : "",
    !f.stored && f.kind !== "youtube" ? `<button class="btn dark" data-action="openLink" data-url="${esc(f.url)}">${icon("link")} Open link</button>` : "",
    f.stored && f.blob && !native() && ["pdf", "image", "video", "text", "code"].includes(f.kind) ? `<button class="btn" data-action="matOpenTab" ${ids}>${icon("arrow")} Open in a new tab</button>` : "",
    f.stored && f.blob ? `<button class="btn ${f.kind === "doc" || f.kind === "other" ? "dark" : ""}" data-action="matExport" ${ids}>${icon(native() ? "share" : "download")} ${native() ? "Open in another app" : "Download"}</button>` : "",
    f.kind === "code" && codeLang(f.name) && f.blob ? `<button class="btn" data-action="matToLab" ${ids}>${icon("code")} Open in Code lab</button>` : "",
  ].filter(Boolean).join("");
  const marks = (f.marks || []).map((m) => `<div class="mark-row"><button class="mark-t" data-action="matSeek" data-t="${m.t}">${fmtTime(m.t)}</button><span class="mark-x">${esc(m.text || "Bookmark")}</span>
    <button class="circle sm ghost-c" data-action="matUnmark" ${ids} data-t="${m.t}" aria-label="Remove bookmark">${icon("x")}</button></div>`).join("");
  return `${head({ title: KINDS[f.kind]?.label || "File", back, right: `<button class="circle" data-action="matDelete" ${ids} aria-label="Delete">${icon("trash")}</button>` })}
    <input class="title-input" placeholder="Title" value="${esc(f.title)}" data-input="file" data-field="title" data-id="${f.id}">
    ${link ? `<a class="topic-link" href="${link.href}">${icon("book")}<span>${esc(link.text)}</span>${icon("chev")}</a>` : ""}
    ${body}
    ${buttons ? `<div class="row wrap mat-actions">${buttons}</div>` : ""}
    ${media ? `<div class="card"><div class="eyebrow">${icon("star")} Bookmarks</div>
      <div class="mark-add"><input class="input" id="markAt" inputmode="numeric" placeholder="now" aria-label="Time, like 12:34. Leave empty for the current moment"><input class="input" id="markText" placeholder="What happens here" maxlength="200"><button class="btn dark sm" data-action="matMark" ${ids}>${icon("plus")} Add</button></div>
      <p class="small muted" style="margin:6px 0 0">Leave the time empty to mark the moment you're at. Tap a time to jump back to it.</p>
      <div id="markList">${marks}</div></div>` : ""}
    <div class="card"><div class="eyebrow">${icon("note")} Your notes on this</div>
      <textarea class="input mat-note" rows="5" placeholder="Key ideas, questions, what to rewatch…" data-input="file" data-field="note" data-id="${f.id}">${esc(f.note || "")}</textarea>
      <div class="small muted" id="saved">Saved automatically</div></div>`;
}

let ytPlayer = null;
let ytApi = null;
function loadYouTubeApi() {
  if (window.YT?.Player) return Promise.resolve();
  if (!ytApi) {
    ytApi = new Promise((resolve, reject) => {
      const prev = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = () => { try { prev?.(); } catch {} resolve(); };
      const s = document.createElement("script");
      s.src = "https://www.youtube.com/iframe_api";
      s.onerror = () => { ytApi = null; reject(new Error("offline")); };
      document.head.appendChild(s);
      setTimeout(() => reject(new Error("timeout")), 15000);
    });
  }
  return ytApi;
}
function mountYouTube(el) {
  ytPlayer = null;
  const fail = () => { if (document.body.contains(el)) el.outerHTML = `<div class="player-off">${icon("play")}<p>The YouTube player didn't load here. Use Open on YouTube, and add bookmarks by typing the time.</p></div>`; };
  loadYouTubeApi().then(() => {
    if (!document.body.contains(el)) return;
    ytPlayer = new window.YT.Player(el, {
      videoId: el.dataset.vid, host: "https://www.youtube-nocookie.com",
      playerVars: { start: Number(el.dataset.start) || 0, rel: 0, playsinline: 1, modestbranding: 1 },
      events: { onError: () => {} },
    });
  }).catch(fail);
}
const mediaEl = () => document.getElementById("matMedia");
function mediaTime() {
  const m = mediaEl();
  if (m) return m.currentTime || 0;
  try { return ytPlayer?.getCurrentTime?.() || 0; } catch { return 0; }
}
function mediaSeek(t) {
  const m = mediaEl();
  if (m) { m.currentTime = t; m.play?.().catch(() => {}); return true; }
  try { if (ytPlayer?.seekTo) { ytPlayer.seekTo(t, true); ytPlayer.playVideo?.(); return true; } } catch {}
  return false;
}
function mediaPlaying() {
  const m = document.querySelector("#view video, #view audio");
  if (m && !m.paused) return true;
  try { return ytPlayer?.getPlayerState?.() === 1; } catch { return false; }
}
async function fillText(el) {
  const f = state.files.find((x) => x.id === el.dataset.id);
  if (!f?.blob) return;
  let text = "";
  try { text = await f.blob.slice(0, 2 * 1024 * 1024).text(); } catch { el.innerHTML = `<p class="muted">Couldn't read this file.</p>`; return; }
  const cut = f.blob.size > 2 * 1024 * 1024 ? `<p class="small muted">Showing the first 2 MB.</p>` : "";
  el.innerHTML = el.classList.contains("prose") ? safeMd(text) + cut : `<pre class="code mat-code"><code>${esc(text)}</code></pre>${cut}`;
}

function openLinkSheet(ctx) {
  const a = ctx.type ? `data-ltype="${ctx.type}" data-lid="${esc(ctx.id)}"` : "";
  openSheet(`<h3 class="sheet-title">${icon("link")} Add a link</h3>
    <p class="small muted" style="margin-top:0">A YouTube video, an article, a course page, a PDF on the web. YouTube videos play inside the app, with bookmarks.</p>
    <label class="field"><span>Link</span><input id="matUrl" type="url" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="https://www.youtube.com/watch?v=…"></label>
    <label class="field"><span>Title (optional)</span><input id="matTitle" placeholder="What is it?" maxlength="160"></label>
    <div class="row stretch"><button class="btn" data-action="closeSheet">Cancel</button><button class="btn dark" data-action="matLinkSave" ${a}>Add</button></div>`);
  setTimeout(() => $("#matUrl")?.focus(), 250);
}
async function youTubeTitle(url) {
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 4000);
    const r = await fetch(`https://www.youtube.com/oembed?format=json&url=${encodeURIComponent(url)}`, { signal: ctrl.signal });
    clearTimeout(timer);
    if (!r.ok) return "";
    return String((await r.json()).title || "").slice(0, 160);
  } catch { return ""; }
}
async function saveMaterial(f) {
  try { await db.put("files", f); } catch (e) {
    toast(/quota/i.test(`${e?.name} ${e?.message}`) ? "Not enough storage space on this device for that file." : `Couldn't save: ${e?.message || e}`);
    return false;
  }
  state.files.push(f);
  markActive();
  await saveProgress();
  return true;
}
function pickFiles(ctx) {
  document.querySelectorAll(".mat-picker").forEach((x) => x.remove());
  const inp = document.createElement("input");
  inp.type = "file";
  inp.multiple = true;
  inp.className = "mat-picker";
  inp.hidden = true;
  inp.addEventListener("change", async () => {
    const files = [...(inp.files || [])];
    inp.remove();
    let added = 0;
    let last = null;
    for (const file of files) {
      if (file.size > MAX_FILE_BYTES) { toast(`${file.name} is over 1 GB, too big to keep in the app.`); continue; }
      const now = new Date().toISOString();
      const f = { id: uid(), title: titleFromName(file.name), name: file.name, kind: kindForFile(file.name, file.type), mime: file.type || "",
        size: file.size, stored: true, localOnly: file.size > DRIVE_FILE_LIMIT, blob: file, linkType: ctx.type || "", linkId: ctx.id || "",
        marks: [], note: "", createdAt: now, updatedAt: now };
      if (await saveMaterial(f)) { added++; last = f; }
    }
    if (!added) return;
    if (added === 1 && last.localOnly) toast("Added. It's over 200 MB, so it stays on this device and doesn't go to Drive.");
    else toast(added === 1 ? `Added ${last.title}` : `Added ${added} files`);
    render();
  });
  document.body.appendChild(inp);
  inp.click();
}

const materialActions = {
  matFilter(el) { ui.matFilter = el.dataset.val; render(); },
  matLink(el) { openLinkSheet({ type: el.dataset.ltype || "", id: el.dataset.lid || "" }); },
  matUpload(el) { pickFiles({ type: el.dataset.ltype || "", id: el.dataset.lid || "" }); },
  async matLinkSave(el) {
    const url = cleanUrl($("#matUrl")?.value);
    if (!url) return toast("That doesn't look like a web link. It should start with https://");
    const kind = kindForUrl(url);
    let title = ($("#matTitle")?.value || "").trim();
    el.disabled = true;
    if (!title && kind === "youtube") title = await youTubeTitle(url);
    if (!title) title = kind === "youtube" ? "YouTube video" : hostOf(url);
    const now = new Date().toISOString();
    const f = { id: uid(), title, kind, url, stored: false, linkType: el.dataset.ltype || "", linkId: el.dataset.lid || "", marks: [], note: "", createdAt: now, updatedAt: now };
    if (!(await saveMaterial(f))) { el.disabled = false; return; }
    closeSheet();
    toast(`Added ${title}`);
    render();
  },
  matNote(el) {
    const type = el.dataset.ltype;
    const id = el.dataset.lid;
    const l = topicLink(type, id);
    const week = type === "day" ? Number(id.split(".")[0]) : null;
    newNote(week, "", l ? l.text.slice(0, 90) : "", topicKeyFor(type, id));
  },
  matOpenTab(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    const u = fileUrl(f);
    if (u) window.open(u, "_blank");
  },
  async matExport(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    if (!f?.blob) return;
    try { await shareBlob(f.name || `${f.title}.${extOf(f.name) || "bin"}`, f.blob, f.title); } catch (e) { if (!/cancel/i.test(e?.message || "")) toast(`Couldn't open it: ${e.message || e}`); }
  },
  async matToLab(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    if (!f?.blob) return;
    const code = await f.blob.text();
    const s = await createSnippet({ lang: codeLang(f.name), title: f.title, code, orig: code, linkType: f.linkType, linkId: f.linkId });
    location.hash = `#/code/${s.id}`;
  },
  async matMark(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    if (!f) return;
    const typed = ($("#markAt")?.value || "").trim();
    let t = typed ? parseTime(typed) : mediaTime();
    if (t === null) return toast("Type the time like 12:34, or leave it empty for the current moment.");
    if (!typed && !t && f.kind === "youtube" && !ytPlayer) return toast("Type the time, like 12:34.");
    f.marks = addMark(f.marks, t, $("#markText")?.value);
    f.updatedAt = new Date().toISOString();
    await db.put("files", f);
    $("#markAt").value = "";
    $("#markText").value = "";
    const list = $("#markList");
    if (list) list.innerHTML = f.marks.map((m) => `<div class="mark-row"><button class="mark-t" data-action="matSeek" data-t="${m.t}">${fmtTime(m.t)}</button><span class="mark-x">${esc(m.text || "Bookmark")}</span>
      <button class="circle sm ghost-c" data-action="matUnmark" data-id="${f.id}" data-t="${m.t}" aria-label="Remove bookmark">${icon("x")}</button></div>`).join("");
    toast(`Bookmarked ${fmtTime(t)}`);
  },
  async matUnmark(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    if (!f) return;
    f.marks = (f.marks || []).filter((m) => m.t !== Number(el.dataset.t));
    f.updatedAt = new Date().toISOString();
    await db.put("files", f);
    el.closest(".mark-row")?.remove();
  },
  matSeek(el) { if (!mediaSeek(Number(el.dataset.t))) toast(`Go to ${fmtTime(Number(el.dataset.t))} in the video`); },
  async matDelete(el) {
    const f = state.files.find((x) => x.id === el.dataset.id);
    if (!f || !confirm(`Delete "${f.title}"?${f.stored ? " The file is removed from this app (and from your Drive folder at the next sync)." : ""}`)) return;
    await db.remove("files", f.id);
    state.files = state.files.filter((x) => x.id !== f.id);
    if (fileUrls.has(f.id)) { URL.revokeObjectURL(fileUrls.get(f.id)); fileUrls.delete(f.id); }
    const link = topicLink(f.linkType, f.linkId);
    location.hash = link?.href || "#/materials";
    toast("Deleted");
  },
};

// ---------- Code lab ----------
const LANGS = { python: "Python", js: "JavaScript" };
const STARTERS = {
  python: "# Write Python here and press Run (Ctrl+Enter on a keyboard).\n# numpy, pandas, scikit-learn, matplotlib and scipy work too.\n\nprint(\"Hello from Python\")\n",
  js: "// Write JavaScript here and press Run (Ctrl+Enter on a keyboard).\n\nconsole.log(\"Hello from JavaScript\");\n",
};
const labRuns = new Map(); // snippet id -> { out, figs, status, running, ok }
async function createSnippet({ lang = "python", title, code, orig, linkType = "", linkId = "", src = "" }) {
  const now = new Date().toISOString();
  const s = { id: uid(), lang, title: title || `${LANGS[lang]} scratchpad`, code: code ?? STARTERS[lang], orig: orig ?? "", stdin: "", linkType, linkId, src, createdAt: now, updatedAt: now };
  await db.put("snippets", s);
  state.snippets.push(s);
  return s;
}
function snippetRow(s) {
  const l = topicLink(s.linkType, s.linkId);
  const first = String(s.code || "").split("\n").find((x) => x.trim() && !/^\s*(#|\/\/)/.test(x)) || "";
  return `<a class="res-row" href="#/code/${s.id}"><span class="bubble ${s.lang === "python" ? "b3" : "b1"}">${icon("code")}</span>
    <span class="rb"><b>${esc(s.title)}</b><small>${LANGS[s.lang] || s.lang}${l ? ` · ${esc(l.text)}` : ""}${!l && first ? ` · ${esc(first.trim().slice(0, 50))}` : ""}</small></span>${icon("chev")}</a>`;
}
function viewCode() {
  const list = [...state.snippets].sort((a, b) => (b.updatedAt || "").localeCompare(a.updatedAt || ""));
  return `${head({ title: "Code lab", hello: "Run Python and JavaScript", right: `<a class="circle" href="#/search" aria-label="Search">${icon("search")}</a>` })}
    <div class="row stretch"><button class="btn primary" data-action="labNew" data-lang="python">${icon("plus")} Python</button><button class="btn" data-action="labNew" data-lang="js">${icon("plus")} JavaScript</button></div>
    <div class="card lab-info"><div class="eyebrow">${icon("bolt")} How it works</div>
      <p class="small" style="margin:0">Code runs right here on your ${native() ? "phone" : "device"}, nothing is sent anywhere. Python comes with ${PY_PACKAGES.join(", ")}; the first Python run downloads about 10 MB and later runs start faster. Charts from matplotlib show under the output. PyTorch and TensorFlow can't run in a browser.</p>
      <p class="small muted" style="margin:8px 0 0">Every worked solution in a lesson has a Run in Code lab button, and every lesson and roadmap day has a practice pad.</p></div>
    ${list.length ? `<div class="section-title">Your code</div><div class="card mat-list">${list.map(snippetRow).join("")}</div>`
      : `<div class="empty">${scene("notes")}<p>Your snippets appear here. Start a Python pad, or open a worked solution in a lesson.</p></div>`}`;
}
function labOutputHtml(run) {
  if (!run) return "";
  return `${esc(run.out || "")}`;
}
function viewSnippet(id) {
  const s = state.snippets.find((x) => x.id === id);
  if (!s) return viewCode();
  const link = topicLink(s.linkType, s.linkId);
  const run = labRuns.get(s.id);
  const ids = `data-id="${s.id}"`;
  return `${head({ title: LANGS[s.lang] || "Code", back: "#/code", right: `<button class="circle" data-action="labMenu" ${ids} aria-label="More">${icon("more")}</button>` })}
    <input class="title-input" placeholder="Title" value="${esc(s.title)}" data-input="snippet" data-field="title" data-id="${s.id}">
    ${link ? `<a class="topic-link" href="${link.href}">${icon("book")}<span>${esc(link.text)}</span>${icon("chev")}</a>` : ""}
    <div class="lab-grid">
      <div class="lab-edit">
        <div class="code-bar"><span class="tag ${s.lang === "python" ? "mint" : "lav"}">${LANGS[s.lang]}</span><span class="small muted" id="saved"></span><span style="flex:1"></span>
          <button class="btn sm ghost" data-action="labIndent" data-dir="out" aria-label="Unindent">⇤</button><button class="btn sm ghost" data-action="labIndent" data-dir="in" aria-label="Indent">⇥</button></div>
        <div id="codeEditor" class="code-editor cm-host" data-id="${s.id}" data-lang="${s.lang}"></div>
        <div class="sym-keys" aria-label="Symbols">${(s.lang === "python" ? [":", "(", ")", "[", "]", "=", "'", '"', "#", ".", ",", "_"] : ["{", "}", "(", ")", "[", "]", "=", ";", "'", '"', ".", "=>"]).map((k) => `<button class="sym" data-action="labKey" data-k="${esc(k)}" tabindex="-1">${esc(k)}</button>`).join("")}</div>
        <details class="stdin-box" ${s.stdin ? "open" : ""}><summary>Input for ${s.lang === "python" ? "input()" : "input()"} <span class="muted">(one line each time it's called)</span></summary>
          <textarea class="input mono" rows="3" spellcheck="false" data-input="snippet" data-field="stdin" data-id="${s.id}">${esc(s.stdin || "")}</textarea></details>
        <div class="row stretch run-row"><button class="btn primary" id="runBtn" data-action="labRun" ${ids} ${run?.running ? "disabled" : ""}>${icon("play")} Run</button>
          <button class="btn" id="stopBtn" data-action="labStop" ${ids} ${run?.running ? "" : "disabled"}>${icon("stop")} Stop</button></div>
        ${native() ? "" : `<p class="small muted center kbd-hints" style="margin:6px 0 0"><kbd>Ctrl</kbd>+<kbd>Enter</kbd> runs · <kbd>Tab</kbd> indents · <kbd>Ctrl</kbd>+<kbd>Space</kbd> suggests · <kbd>Ctrl</kbd>+<kbd>/</kbd> comments</p>`}
      </div>
      <div class="lab-out card"><div class="row between"><div class="eyebrow" style="margin:0">${icon("list")} Output</div><button class="btn sm ghost" data-action="labClear" ${ids}>Clear</button></div>
        <p class="small muted" id="codeStatus" role="status">${esc(run?.status || (run ? "" : "Press Run to see what your code prints."))}</p>
        <pre class="code out lab-pre" id="codeOut">${labOutputHtml(run)}</pre>
        <div id="codeFigs">${(run?.figs || []).map((b64) => `<img class="lab-fig" alt="Chart from your code" src="data:image/png;base64,${b64}">`).join("")}</div></div>
    </div>`;
}
function labAppend(id, m) {
  const run = labRuns.get(id);
  if (!run) return;
  const here = location.hash === `#/code/${id}`;
  if (m.type === "out" || m.type === "err") {
    run.out = (run.out + m.text).slice(-200000);
    if (here) {
      const pre = $("#codeOut");
      if (pre) {
        const span = document.createElement("span");
        if (m.type === "err") span.className = "err";
        span.textContent = m.text;
        pre.appendChild(span);
        pre.scrollTop = pre.scrollHeight;
      }
    }
  } else if (m.type === "status") {
    run.status = m.text;
    if (here && $("#codeStatus")) $("#codeStatus").textContent = m.text;
  } else if (m.type === "figure") {
    run.figs.push(m.png);
    if (here && $("#codeFigs")) $("#codeFigs").insertAdjacentHTML("beforeend", `<img class="lab-fig" alt="Chart from your code" src="data:image/png;base64,${m.png}">`);
  }
}
async function runSnippet(id) {
  const s = state.snippets.find((x) => x.id === id);
  if (!s) return;
  if (codeView && codeViewId === id) {
    const text = codeView.state.doc.toString();
    if (text !== s.code) { s.code = text; s.updatedAt = new Date().toISOString(); }
    clearTimeout(saveTimer);
    await db.put("snippets", s);
  }
  const run = { out: "", figs: [], status: s.lang === "python" ? "Starting…" : "Running…", running: true, started: Date.now() };
  labRuns.set(id, run);
  if (location.hash === `#/code/${id}`) {
    $("#codeOut").textContent = "";
    $("#codeFigs").innerHTML = "";
    $("#codeStatus").textContent = run.status;
    $("#runBtn").disabled = true;
    $("#stopBtn").disabled = false;
  }
  if (s.lang === "python") setTimeout(() => { if (run.running && run.status === "Starting…") labAppend(id, { type: "status", text: "Running…" }); }, 50);
  const res = await runCode(s.lang, s.code, s.stdin, (m) => labAppend(id, m));
  run.running = false;
  run.ok = res.ok;
  const secs = ((Date.now() - run.started) / 1000).toFixed(1);
  run.status = res.stopped ? "Stopped." : res.ok ? `Finished in ${secs} s${run.out ? "" : " (nothing was printed)"}.` : `Stopped with an error after ${secs} s.`;
  if (location.hash === `#/code/${id}`) {
    $("#codeStatus").textContent = run.status;
    $("#runBtn").disabled = false;
    $("#stopBtn").disabled = true;
  }
  markActive();
  await saveProgress();
}
// The Code lab editor (CodeMirror). One at a time, made after the page is drawn.
let codeView = null;
let codeViewId = null;
function mountCodeEditor(host) {
  const s = state.snippets.find((x) => x.id === host.dataset.id);
  if (!s) return;
  if (codeView) codeView.destroy();
  codeViewId = s.id;
  codeView = createEditor(host, {
    doc: s.code || "",
    lang: s.lang,
    label: `${LANGS[s.lang] || "Code"} code`,
    onRun: () => runSnippet(s.id),
    onChange: (text) => {
      s.code = text;
      s.updatedAt = new Date().toISOString();
      clearTimeout(saveTimer);
      const el = $("#saved");
      if (el) el.textContent = "Saving…";
      saveTimer = setTimeout(async () => { await db.put("snippets", s); const t = $("#saved"); if (t) t.textContent = "Saved"; }, SAVE_DELAY_MS);
    },
  });
}
function dropCodeEditor() {
  if (codeView && !codeView.dom.isConnected) { codeView.destroy(); codeView = null; codeViewId = null; }
}
const labActions = {
  async labNew(el) {
    const lang = el.dataset.lang === "js" ? "js" : "python";
    const s = await createSnippet({ lang });
    location.hash = `#/code/${s.id}`;
  },
  labRun(el) { runSnippet(el.dataset.id); },
  labStop(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (s) stopCode(s.lang);
  },
  labClear(el) {
    labRuns.delete(el.dataset.id);
    if ($("#codeOut")) { $("#codeOut").textContent = ""; $("#codeFigs").innerHTML = ""; $("#codeStatus").textContent = ""; }
  },
  labIndent(el) { if (codeView) editorIndent(codeView, el.dataset.dir); },
  labKey(el) { if (codeView) editorInsert(codeView, el.dataset.k); },
  labMenu(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (!s) return;
    const ids = `data-id="${s.id}"`;
    openSheet(`<h3 class="sheet-title">${esc(s.title)}</h3><div class="stack">
      ${s.orig ? `<button class="btn wide" data-action="labReset" ${ids}>${icon("undo")} Put the original code back</button>` : ""}
      <button class="btn wide" data-action="labCopy" ${ids}>${icon("copy")} Copy the code</button>
      <button class="btn wide" data-action="labDownload" ${ids}>${icon(native() ? "share" : "download")} ${native() ? "Share as a file" : "Download as a file"}</button>
      <button class="btn wide" data-action="labDuplicate" ${ids}>${icon("layers")} Make a copy</button>
      <button class="btn wide danger" data-action="labDelete" ${ids}>${icon("trash")} Delete</button></div>`);
  },
  async labReset(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (!s?.orig || !confirm("Replace your code with the original?")) return;
    s.code = s.orig;
    s.updatedAt = new Date().toISOString();
    await db.put("snippets", s);
    closeSheet();
    render();
  },
  async labCopy(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    closeSheet();
    toast((await copyText(s?.code || "")) ? "Code copied" : "Couldn't copy");
  },
  async labDownload(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (!s) return;
    closeSheet();
    const name = `${s.title.replace(/[^\w-]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 60) || "code"}.${s.lang === "python" ? "py" : "js"}`;
    try { await shareBlob(name, new Blob([s.code], { type: "text/plain" }), s.title); } catch {}
  },
  async labDuplicate(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (!s) return;
    closeSheet();
    const c = await createSnippet({ lang: s.lang, title: `${s.title} (copy)`, code: s.code, orig: s.orig, linkType: s.linkType, linkId: s.linkId });
    location.hash = `#/code/${c.id}`;
  },
  async labDelete(el) {
    const s = state.snippets.find((x) => x.id === el.dataset.id);
    if (!s || !confirm(`Delete "${s.title}"?`)) return;
    closeSheet();
    await db.remove("snippets", s.id);
    state.snippets = state.snippets.filter((x) => x.id !== s.id);
    labRuns.delete(s.id);
    location.hash = "#/code";
  },
  // From a worked solution: reuse the snippet made from it before, so your edits stay.
  async solutionLab(el) {
    const plan = planById(el.dataset.pid);
    const f = plan && findLesson(plan, el.dataset.lid);
    const sol = f?.l.solutions?.[Number(el.dataset.i)];
    if (!sol?.code) return;
    const src = `${plan.id}:${f.l.id}:${el.dataset.i}`;
    let s = state.snippets.find((x) => x.src === src);
    if (!s) s = await createSnippet({ lang: "python", title: sol.title, code: sol.code, orig: sol.code, linkType: "lesson", linkId: `${plan.id}:${f.l.id}`, src });
    location.hash = `#/code/${s.id}`;
  },
  // A practice pad for a lesson or roadmap day.
  async labFor(el) {
    const type = el.dataset.ltype;
    const id = el.dataset.lid;
    let s = state.snippets.find((x) => x.linkType === type && x.linkId === id && !x.src);
    if (!s) {
      const l = topicLink(type, id);
      const title = `Practice: ${(l?.text || "").split(" · ").pop() || "scratchpad"}`.slice(0, 100);
      s = await createSnippet({ lang: "python", title, code: `# ${title}\n# Try today's idea in code. Press Run to see the output.\n\n`, linkType: type, linkId: id });
    }
    location.hash = `#/code/${s.id}`;
  },
};

// ---------- search ----------
let searchIndex = null;
function buildSearchIndex() {
  const out = [];
  for (const w of WEEKS) {
    for (const d of w.days) {
      const key = `${w.week}.${d.day}`;
      const t = TOPICS[key];
      out.push({ type: "Roadmap", title: `Week ${w.week} · ${d.day}: ${plain(d.topic)}`, sub: `Week ${w.week}`,
        text: [plain(d.tasks), ...(t ? [...t.sub, ...t.focus, ...t.mistakes].map(plain) : [])].join(" "), href: t ? `#/topic/${key}` : `#/week/${w.week}` });
    }
  }
  for (const p of state.plans) {
    for (const m of p.modules || []) {
      for (const l of m.lessons || []) {
        out.push({ type: "Lesson", title: l.title, sub: p.title, href: `#/lesson/${p.id}/${l.id}`,
          text: [m.title, ...(l.objectives || []), l.content, ...(l.keyPoints || []), l.practice, ...(l.solutions || []).map((s) => `${s.title} ${s.approach || ""}`)].filter(Boolean).join(" ") });
      }
    }
  }
  for (const n of state.notes) out.push({ type: "Note", title: n.title || "Untitled note", text: n.body || "", href: `#/note/${n.id}` });
  for (const f of state.files) out.push({ type: KINDS[f.kind]?.label || "File", title: f.title, text: [f.name, f.url, f.note, ...(f.marks || []).map((m) => m.text)].filter(Boolean).join(" "), href: `#/file/${f.id}` });
  for (const s of state.snippets) out.push({ type: "Code", title: s.title, text: s.code || "", href: `#/code/${s.id}` });
  for (const p of state.projects) out.push({ type: "Project", title: p.title, text: [p.notes, p.results, ...(p.requirements || [])].filter(Boolean).map(plain).join(" "), href: `#/project/${p.id}` });
  for (const p of state.pages) if (p.title) out.push({ type: "Handwritten", title: p.title, text: "", href: "#/pages" });
  return out;
}
function searchResultsHtml(q) {
  if (!q.trim()) return `<p class="small muted center" style="margin-top:24px">Search roadmap days, lessons, notes, your files and your code.</p>`;
  if (!searchIndex) searchIndex = buildSearchIndex();
  const hits = searchEntries(searchIndex, q);
  if (!hits.length) return `<div class="empty">Nothing matches “${esc(q)}”.</div>`;
  return `<div class="card mat-list">${hits.map((h) => `<a class="res-row" href="${h.href}"><span class="tag lav">${esc(h.type)}</span>
    <span class="rb"><b>${esc(h.title)}</b><small>${esc(h.sub ? `${h.sub} · ${h.snippet}` : h.snippet)}</small></span>${icon("chev")}</a>`).join("")}</div>`;
}
function viewSearch() {
  searchIndex = null;
  const q = ui.searchQuery || "";
  setTimeout(() => { const i = $("#searchInput"); if (i && document.activeElement !== i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }, 60);
  return `${head({ title: "Search", back: "#/learn" })}
    <input class="search" id="searchInput" type="search" enterkeyhint="search" placeholder="Search everything" value="${esc(q)}" data-input="search" autocomplete="off">
    <div id="searchResults">${searchResultsHtml(q)}</div>`;
}

// ---------- after a view is drawn ----------
function mountView() {
  const yt = document.getElementById("ytPlayer");
  if (yt) mountYouTube(yt); else ytPlayer = null;
  const txt = document.getElementById("matText");
  if (txt) fillText(txt);
  dropCodeEditor();
  const ed = document.getElementById("codeEditor");
  if (ed) {
    try { mountCodeEditor(ed); } catch (e) { console.warn("Code editor:", e); }
    // Start loading Python in the background while the learner reads the code, so the first Run is quicker.
    if (ed.dataset.lang === "python") { try { warmPython(); } catch (e) { console.warn(e); } }
  }
}

// ---------- install as an app (web) ----------
let installPrompt = null;
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  installPrompt = e;
  if (location.hash === "#/settings" && !editing()) render();
});
window.addEventListener("appinstalled", () => { installPrompt = null; });
function installCard() {
  if (native() || !installPrompt) return "";
  return `<div class="card sync-card"><div class="sync-head"><span class="sync-ic">${icon("download")}</span><div><h3>Install as an app</h3>
    <p class="small muted" style="margin:0">Opens in its own window and works offline.</p></div></div>
    <button class="btn dark wide" data-action="installApp">${icon("download")} Install</button></div>`;
}
const webActions = {
  async installApp() {
    if (!installPrompt) return;
    installPrompt.prompt();
    try { await installPrompt.userChoice; } catch {}
    installPrompt = null;
    render();
  },
  async copyText(el) { toast((await copyText(el.dataset.v)) ? "Copied" : "Couldn't copy"); },
};

const labRunning = () => [...labRuns.values()].some((r) => r.running);

const syncActions = {
  async copySha(el) { toast((await copyText(el.dataset.v)) ? "SHA-1 copied" : "Couldn't copy"); },
  async driveConnect(el) {
    el.disabled = true;
    const line = document.createElement("p");
    line.className = "sync-line";
    line.textContent = "Waiting for Google sign-in…";
    el.before(line);
    try {
      const r = await connectDrive();
      await refreshSyncInfo();
      await load();
      applyTheme();
      render();
      toast(r?.firstSync ? "Connected. Your data is now in the Roadmap Tracker folder in Drive." : "Connected to Google Drive");
    } catch (e) {
      await refreshSyncInfo();
      render();
      toast(e.code === "CANCELLED" ? "Google Drive wasn't connected" : e.message || "Couldn't connect to Google Drive");
    }
  },
  async driveSync(el) {
    el.disabled = true;
    try { await runSync("manual"); } catch (e) {
      if (e.code === "NEEDS_SIGN_IN") {
        try { await syncInteractive(); await refreshSyncInfo(); await load(); render(); toast("Synced with Google Drive"); return; } catch (e2) { if (e2.code === "CANCELLED") return render(); e = e2; }
      }
      toast(e.message || "Sync didn't finish");
      render();
    }
  },
  async driveDisconnect() {
    if (!confirm("Stop syncing with Google Drive? Your data stays on this device and in your Drive folder.")) return;
    clearTimeout(syncTimer);
    await disconnectDrive();
    await refreshSyncInfo();
    render();
    toast("Google Drive disconnected");
  },
};

// ---------- sheets ----------
function openSheet(html) {
  $("#sheetPanel").innerHTML = `<div class="grab"></div>${html}`;
  $("#sheet").hidden = false;
}
function closeSheet() {
  aiBusy = null;
  if (recorder.isRecording && recContext) recorder.cancel();
  clearInterval(recTimer);
  recContext = null;
  $("#sheet").hidden = true;
}

function openRecorder(ctx) {
  recContext = { ...ctx, result: null };
  openSheet(`<input id="recTitle" class="title-input" style="text-align:center;font-size:20px" value="${esc(ctx.title || "Recording")}" aria-label="Recording title">
    <div class="rec-time" id="recTime">0:00</div><div class="wave" id="recWave">${"<i></i>".repeat(14)}</div>
    <button id="recBtn" class="rec-btn" data-action="recToggle" aria-label="Start recording">${icon("mic")}</button>
    <div id="recHint" class="muted center small" style="margin-bottom:14px">Tap to start</div>
    <div class="row stretch"><button class="btn" data-action="closeSheet">Discard</button><button id="recSave" class="btn dark" data-action="recSave" disabled>Save</button></div>`);
}
async function toggleRecording() {
  if (recorder.isRecording) {
    clearInterval(recTimer);
    recContext.result = await recorder.stop();
    $("#recBtn").classList.remove("on");
    $("#recBtn").innerHTML = icon("mic");
    $("#recWave").classList.remove("on");
    $("#recHint").textContent = "Recorded. Save it or discard";
    $("#recSave").disabled = false;
    return;
  }
  try { await recorder.start(); } catch (e) {
    return toast(e.name === "NotAllowedError" ? "Microphone blocked. Allow it in Android settings." : e.message);
  }
  tap();
  recContext.result = null;
  $("#recSave").disabled = true;
  $("#recBtn").classList.add("on");
  $("#recBtn").innerHTML = icon("pause");
  $("#recWave").classList.add("on");
  $("#recHint").textContent = "Recording… tap to stop";
  recTimer = setInterval(() => { const t = $("#recTime"); if (t) t.textContent = fmtDur(recorder.elapsedSec); }, 500);
}
async function storeRecording(result, ctx, title) {
  const r = { id: uid(), title: title || "Recording", blob: result.blob, mime: result.mime, duration: result.duration, createdAt: new Date().toISOString(),
    linkType: ctx.linkType || "general", linkId: ctx.linkId || "", week: ctx.week ? Number(ctx.week) : null };
  await db.put("recordings", r);
  state.recordings.push(r);
  markActive();
  await saveProgress();
  return r;
}
async function saveRecording() {
  if (!recContext?.result) return;
  await storeRecording(recContext.result, recContext, $("#recTitle").value.trim());
  closeSheet();
  toast(`Recording saved · +${XP.recording} XP`);
  render();
}

function openReminders() {
  const rem = state.settings.reminder || { on: false, time: "21:00" };
  openSheet(`<div class="art" style="width:150px;margin:0 auto">${mascot("wave")}</div>
    <h3 class="center" style="margin:0 0 4px;font-size:22px">Study reminders</h3>
    <p class="center small muted" style="margin:0 0 12px">A nudge at the same time every day keeps the streak alive.</p>
    <div class="card" style="box-shadow:none">
      <div class="setting"><div class="s"><b>Daily reminder</b><div class="small muted">"Time for today's 40 minutes"</div></div>
      <label class="switch"><input type="checkbox" id="remOn" ${rem.on ? "checked" : ""}><span></span></label></div>
      <label class="field" style="margin-bottom:0"><span>Time</span><input type="time" id="remTime" value="${esc(rem.time || "21:00")}"></label></div>
    <div class="row stretch"><button class="btn" data-action="closeSheet">Cancel</button><button class="btn dark" data-action="saveReminder">Save</button></div>`);
}
async function applyReminder(rem) {
  if (!native()) return rem.on ? "Reminders work in the Android app" : null;
  await LocalNotifications.cancel({ notifications: [{ id: REMINDER_ID }] }).catch(() => {});
  if (!rem.on) return null;
  const perm = await LocalNotifications.requestPermissions();
  if (perm.display !== "granted") throw new Error("Notifications are blocked for this app in Android settings.");
  const [hour, minute] = rem.time.split(":").map(Number);
  await LocalNotifications.schedule({ notifications: [{
    id: REMINDER_ID, title: "Time for today's 40 minutes", body: "Open your roadmap, take the daily quiz and tick off today's task.",
    schedule: { on: { hour, minute }, allowWhileIdle: true },
  }] });
  return null;
}

// ---------- actions ----------
async function newNote(week, body = "", title = "", topicKey = null) {
  const n = { id: uid(), title, body, week: week ? Number(week) : null, topicKey, createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
  await db.put("notes", n);
  state.notes.push(n);
  markActive();
  await saveProgress();
  location.hash = `#/note/${n.id}`;
}
function journalTemplate(week) {
  return `Learned (3 bullets, own words):
-
-
-

Still confusing:

Mistakes I made (code, concepts, communication):

Interview question I answered badly + better answer:

AI usage (what I asked, could I have done it alone?):

Evaluation score this week: ${week ? `${rubricScore(week) ?? "?"}/12` : "?/12"}

Carry-over to next week:
`;
}
async function setDone(key, value) {
  const wk = Number((key.match(/^w(\d+)\./) || [])[1]);
  const before = wk ? weekPct(WEEKS[wk - 1]) : 0;
  state.progress[key] = value;
  if (value) markActive();
  await saveProgress();
  tap();
  render();
  if (wk && before < 100 && weekPct(WEEKS[wk - 1]) === 100) { cheer(); toast(`Week ${wk} complete!`); }
  else if (value) toast(`+${XP.item} XP`);
}

const actions = {
  toggle(el) { return setDone(el.dataset.key, !state.progress[el.dataset.key]); },
  toggleDone(el) { return setDone(el.dataset.key, true); },
  async conf(el) {
    const key = el.dataset.key;
    const v = Number(el.dataset.val);
    state.progress[key] = state.progress[key] === v ? v - 1 : v;
    markActive();
    await saveProgress();
    tap();
    render();
  },
  async rubric(el) {
    const key = `w${el.dataset.week}.rubric`;
    const r = state.progress[key] || [null, null, null, null, null, null];
    const v = Number(el.dataset.val);
    const i = Number(el.dataset.idx);
    r[i] = r[i] === v ? null : v;
    state.progress[key] = r;
    await saveProgress();
    tap();
    render();
    const s = rubricScore(el.dataset.week);
    if (r.every((x) => x !== null) && s >= RUBRIC_PASS) cheer();
  },
  async status(el) {
    const p = state.projects.find((x) => x.id === el.dataset.id);
    const wasDone = p.status === "Done";
    p.status = el.dataset.val;
    p.updatedAt = new Date().toISOString();
    await db.put("projects", p);
    markActive();
    await saveProgress();
    tap();
    render();
    if (!wasDone && p.status === "Done") { cheer(); toast(`Project shipped · +${XP.project} XP`); }
  },
  projDone(el) {
    const p = state.projects.find((x) => x.id === el.dataset.id);
    return actions.status({ dataset: { id: p.id, val: p.status === "Done" ? "In progress" : "Done" } });
  },
  async saveStart() {
    const v = $("#startInput").value;
    if (!v) return toast("Pick a date first");
    state.settings.startDate = v;
    state.settings.onboarded = true;
    const name = $("#nameInput")?.value.trim();
    if (name) state.settings.name = name;
    await saveSettings();
    toast("Schedule saved");
    location.hash = "#/today";
    render();
  },
  async onboardOwn() {
    const name = $("#nameInput")?.value.trim();
    if (name) state.settings.name = name;
    state.settings.onboarded = true;
    await saveSettings();
    location.hash = "#/new-plan";
    render();
  },
  planFilter(el) { ui.planFilter = el.dataset.val; render(); },
  notesWeek(el) { ui.notesWeek = el.dataset.val; render(); },
  projFilter(el) { ui.projFilter = el.dataset.val; render(); },
  audioFilter(el) { ui.audioFilter = el.dataset.val; render(); },
  record(el) { openRecorder({ title: el.dataset.title, linkType: el.dataset.ltype, linkId: el.dataset.lid, week: el.dataset.week }); },
  recToggle: toggleRecording,
  recSave: saveRecording,
  closeSheet,
  newNote(el) { newNote(el.dataset.week || null); },
  journal(el) { const w = Number(el.dataset.week); newNote(w, journalTemplate(w), `Week ${w} journal`); },
  topicNote(el) {
    const w = Number(el.dataset.week);
    const day = el.dataset.day;
    const row = WEEKS[w - 1].days.find((d) => d.day === day);
    const t = TOPICS[`${w}.${day}`];
    const short = plain(row.topic).split(/[;.]/)[0].slice(0, 70);
    const existing = state.notes.find((x) => x.topicKey === `${w}.${day}`);
    if (existing) { location.hash = `#/note/${existing.id}`; return; }
    const body = `In my own words:\n\n\nKey points:\n${t.sub.map((s) => `- ${plain(s)}: `).join("\n")}\n\nStill unclear:\n`;
    newNote(w, body, `W${w} ${day}: ${short}`, `${w}.${day}`);
  },
  async openLink(el) {
    const url = el.dataset.url;
    try {
      if (native()) await Browser.open({ url, toolbarColor: document.documentElement.dataset.theme === "dark" ? "#0E0E16" : "#FFFFFF" });
      else window.open(url, "_blank", "noopener");
    } catch (e) { toast("Couldn't open link: " + (e.message || e)); }
  },
  async template(el) {
    const n = state.notes.find((x) => x.id === el.dataset.id);
    n.body = (n.body ? n.body + "\n\n" : "") + journalTemplate(n.week);
    if (!n.title) n.title = n.week ? `Week ${n.week} journal` : "Journal";
    n.updatedAt = new Date().toISOString();
    await db.put("notes", n);
    render();
  },
  async deleteNote(el) {
    if (!confirm("Delete this note?")) return;
    await db.remove("notes", el.dataset.id);
    state.notes = state.notes.filter((n) => n.id !== el.dataset.id);
    location.hash = "#/notes";
  },
  async newProject() {
    const p = { id: uid(), title: "New project", week: null, status: "Not started", requirements: [], repoUrl: "", results: "", notes: "",
      createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
    await db.put("projects", p);
    state.projects.push(p);
    location.hash = `#/project/${p.id}`;
  },
  async deleteProject(el) {
    if (!confirm("Delete this project? Its recordings stay in Recordings.")) return;
    await db.remove("projects", el.dataset.id);
    state.projects = state.projects.filter((p) => p.id !== el.dataset.id);
    location.hash = "#/projects";
  },
  async play(el) {
    const r = state.recordings.find((x) => x.id === el.dataset.id);
    if (!r?.blob) return toast("This recording has no audio data.");
    if (playingId === r.id) { player.paused ? player.play() : player.pause(); return; }
    player.pause();
    const old = document.querySelector(`[data-pbar="${playingId}"]`);
    if (old) old.style.width = "0%";
    playingId = r.id;
    player.src = blobUrl(r);
    try { await player.play(); } catch (e) { toast("Can't play this clip: " + e.message); }
  },
  async renameRec(el) {
    const r = state.recordings.find((x) => x.id === el.dataset.id);
    const t = prompt("Rename recording", r.title);
    if (t === null || !t.trim()) return;
    r.title = t.trim();
    await db.put("recordings", r);
    render();
  },
  async shareRec(el) {
    const r = state.recordings.find((x) => x.id === el.dataset.id);
    const safe = r.title.replace(/[^A-Za-z0-9 _.-]/g, "").trim().replace(/\s+/g, "_").slice(0, 60) || "recording";
    try { await shareBlob(`${safe}.${extForMime(r.mime)}`, r.blob, r.title); } catch (e) {
      if (!String(e.message || e).toLowerCase().includes("cancel")) toast("Couldn't share: " + (e.message || e));
    }
  },
  async deleteRec(el) {
    if (!confirm("Delete this recording permanently?")) return;
    if (playingId === el.dataset.id) { player.pause(); playingId = null; }
    if (blobUrls.has(el.dataset.id)) { URL.revokeObjectURL(blobUrls.get(el.dataset.id)); blobUrls.delete(el.dataset.id); }
    await db.remove("recordings", el.dataset.id);
    state.recordings = state.recordings.filter((r) => r.id !== el.dataset.id);
    render();
  },
  async backup() {
    toast("Preparing backup…");
    try {
      const info = await exportBackup();
      state.settings.lastBackup = new Date().toISOString();
      await saveSettings();
      toast(`Backup ready: ${plural(info.plans, "plan")}, ${plural(info.notes, "note")}, ${plural(info.pages, "handwritten page")}, ${plural(info.recordings, "recording")}, ${plural(info.files || 0, "material")}, ${plural(info.snippets || 0, "snippet")}${info.filesLeftOut ? `. ${plural(info.filesLeftOut, "file")} over 20 MB left out` : ""}`);
      render();
    } catch (e) {
      if (!String(e.message || e).toLowerCase().includes("cancel")) toast("Backup failed: " + (e.message || e));
    }
  },
  restore() { $("#restoreInput").click(); },
  reminders: openReminders,
  async saveReminder() {
    const rem = { on: $("#remOn").checked, time: $("#remTime").value || "21:00" };
    try {
      const note = await applyReminder(rem);
      state.settings.reminder = rem;
      await saveSettings();
      closeSheet();
      toast(note || (rem.on ? `Reminder set for ${rem.time} daily` : "Reminder off"));
      render();
    } catch (e) { toast(e.message); }
  },
  // quiz
  pick(el) {
    if (!quiz || quiz.picked !== null) return;
    const i = Number(el.dataset.i);
    quiz.picked = i;
    quiz.answers[quiz.i] = i === quiz.questions[quiz.i].a;
    tap();
    render();
  },
  qnext() {
    if (!quiz || quiz.picked === null) return;
    if (quiz.i >= quiz.questions.length - 1) return finishQuiz();
    quiz.i++;
    quiz.picked = null;
    render();
  },
  quizAgain() { quiz = buildQuiz(); render(); },
  // focus
  async focusToggle() {
    if (focus.running) {
      focus.remaining = focusLeft();
      focus.running = false;
      addStudySeconds((focus.segStart || 0) - focus.remaining);
      focus.segStart = 0;
      saveProgress();
      releaseWake();
      if (native()) LocalNotifications.cancel({ notifications: [{ id: FOCUS_NOTIFY_ID }] }).catch(() => {});
    } else {
      if (focus.finished || focus.remaining <= 0) { focus.remaining = focus.minutes * 60; focus.finished = false; }
      focus.endsAt = Date.now() + focus.remaining * 1000;
      focus.segStart = focus.remaining;
      focus.running = true;
      requestWake();
      if (native()) {
        try {
          const perm = await LocalNotifications.requestPermissions();
          if (perm.display === "granted") await LocalNotifications.schedule({ notifications: [{ id: FOCUS_NOTIFY_ID, title: "Focus session done", body: "Nice work. Tick off today's task.", schedule: { at: new Date(focus.endsAt), allowWhileIdle: true } }] });
        } catch {}
      }
    }
    tap();
    render();
  },
  focusReset() {
    if (focus.running) { addStudySeconds((focus.segStart || 0) - focusLeft()); saveProgress(); }
    focus = { minutes: focus.minutes, endsAt: 0, remaining: focus.minutes * 60, running: false, finished: false };
    releaseWake();
    if (native()) LocalNotifications.cancel({ notifications: [{ id: FOCUS_NOTIFY_ID }] }).catch(() => {});
    render();
  },
  focusLen(el) {
    if (focus.running) return;
    const m = Number(el.dataset.val);
    focus = { minutes: m, endsAt: 0, remaining: m * 60, running: false, finished: false };
    render();
  },
  // drill
  async drillStart() {
    try { await recorder.start(); } catch (e) {
      return toast(e.name === "NotAllowedError" ? "Microphone blocked. Allow it in Android settings." : e.message);
    }
    tap();
    drill.phase = "recording";
    drill.endsAt = Date.now() + DRILL_SECONDS * 1000;
    render();
  },
  async drillStop() {
    if (!drill || drill.phase !== "recording") return;
    clearInterval(drillTimer);
    drill.phase = "saving";
    const result = await recorder.stop();
    const q = WEEKS[drill.n - 1].questions[drill.i];
    if (result) await storeRecording(result, { linkType: "question", linkId: `q:${drill.n}.${drill.i}`, week: drill.n }, `Drill W${drill.n} Q${drill.i + 1}: ${plain(q).slice(0, 60)}`);
    drill.phase = "done";
    cheer();
    render();
  },
  drillNext() { drill = null; location.hash === "#/drill" ? render() : (location.hash = "#/drill"); },
  back(el) { if (el.dataset.href) location.hash = el.dataset.href; },
};
Object.assign(actions, planActions, pageActions, syncActions, materialActions, labActions, webActions);

document.addEventListener("click", (e) => {
  if (e.target === $("#sheet")) return closeSheet();
  // Web links open in the in-app browser so the app itself never navigates away.
  const link = e.target.closest("a[href]");
  if (link && /^https?:/i.test(link.getAttribute("href"))) {
    e.preventDefault();
    return actions.openLink({ dataset: { url: link.href } });
  }
  const el = e.target.closest("[data-action]");
  if (!el || el.disabled) return;
  const fn = actions[el.dataset.action];
  if (!fn) return;
  e.preventDefault();
  fn(el);
});

document.addEventListener("change", async (e) => {
  const el = e.target;
  if (el.id === "restoreInput" && el.files?.[0]) {
    if (!confirm("Replace all data on this device with this backup?")) { el.value = ""; return; }
    try {
      const info = await restoreBackup(await el.files[0].text());
      await load();
      try { await ensureBuiltinPlans(); } catch {}
      scheduleSync(2000);
      toast(`Restored ${[plural(info.notes, "note"), plural(info.pages, "handwritten page"), plural(info.recordings, "recording"), plural(info.files || 0, "material"), plural(info.snippets || 0, "snippet")].join(", ")}`);
      location.hash = "#/today";
      render();
    } catch (err) { toast("Restore failed: " + err.message); }
    el.value = "";
    return;
  }
  if (el.id === "planFile" && el.files?.[0]) {
    const file = el.files[0];
    el.value = "";
    if (file.size > 5 * 1024 * 1024) return toast("That file is too big for a plan (over 5 MB).");
    ui.importText = await file.text();
    ui.importResult = parsePlanText(ui.importText);
    ui.importSource = "file";
    render();
    return;
  }
  const kind = el.dataset.change;
  if (kind === "noteWeek") {
    const n = state.notes.find((x) => x.id === el.dataset.id);
    n.week = el.value ? Number(el.value) : null;
    n.updatedAt = new Date().toISOString();
    await db.put("notes", n);
  } else if (kind === "projectWeek") {
    const p = state.projects.find((x) => x.id === el.dataset.id);
    p.week = el.value ? Number(el.value) : null;
    await db.put("projects", p);
  }
});

document.addEventListener("input", (e) => {
  const el = e.target;
  const kind = el.dataset.input;
  if (kind === "noteSearch") {
    ui.notesQuery = el.value;
    const q = el.value.toLowerCase();
    $("#noteList").innerHTML = notesList(state.notes.filter((n) => (ui.notesWeek === "all" || String(n.week) === ui.notesWeek) && (!q || (n.title + " " + n.body).toLowerCase().includes(q)))
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)));
  } else if (kind === "note" || kind === "project") {
    const list = kind === "note" ? state.notes : state.projects;
    const item = list.find((x) => x.id === el.dataset.id);
    item[el.dataset.field] = el.value;
    item.updatedAt = new Date().toISOString();
    clearTimeout(saveTimer);
    const s = $("#saved");
    if (s) s.textContent = "Saving…";
    saveTimer = setTimeout(async () => { await db.put(kind === "note" ? "notes" : "projects", item); const t = $("#saved"); if (t) t.textContent = "Saved"; }, SAVE_DELAY_MS);
  } else if (kind === "np") {
    const f = el.dataset.field;
    ui.newPlan[f] = el.type === "number" ? Math.min(Number(el.max) || 99, Math.max(Number(el.min) || 1, Number(el.value) || 1)) : el.value;
    const pre = $("#npPrompt");
    if (pre) pre.textContent = npPrompt();
    const cnt = $("#npCount");
    if (cnt) cnt.textContent = npCountText();
  } else if (kind === "file" || kind === "snippet") {
    const store = kind === "file" ? "files" : "snippets";
    const item = state[store].find((x) => x.id === el.dataset.id);
    if (!item) return;
    item[el.dataset.field] = el.value;
    item.updatedAt = new Date().toISOString();
    clearTimeout(saveTimer);
    const s = $("#saved");
    if (s) s.textContent = "Saving…";
    saveTimer = setTimeout(async () => { await db.put(store, item); const t = $("#saved"); if (t) t.textContent = "Saved"; }, SAVE_DELAY_MS);
  } else if (kind === "search") {
    ui.searchQuery = el.value;
    const box = $("#searchResults");
    if (box) box.innerHTML = searchResultsHtml(el.value);
  } else if (kind === "setting") {
    state.settings[el.dataset.field] = el.value.trim ? el.value.trim() : el.value;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveSettings, SAVE_DELAY_MS);
  }
});

document.addEventListener("keydown", (e) => {
  const typing = typingField(document.activeElement);
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); location.hash = "#/search"; return; }
  if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); location.hash = "#/search"; return; }
  if (e.key === "Escape") {
    if (e.target.closest?.(".chat-panel")) return;
    if (!$("#sheet").hidden) { closeSheet(); return; }
    if (viewer) { closeViewer(true); return; }
  }
});
window.addEventListener("hashchange", () => {
  if (!$("#sheet").hidden) closeSheet();
  if (viewer) closeViewer(true);
  if (sketch) closeSketch(true);
  if (!location.hash.startsWith("#/quiz")) { clearInterval(quizTimer); if (quiz?.finished) quiz = null; }
  if (location.hash !== "#/review") ui.review = null;
  if (!location.hash.startsWith("#/drill") && drill) {
    if (drill.phase === "recording") { recorder.cancel(); clearInterval(drillTimer); }
    drill = null;
  }
  render();
});
// Keep the field being typed in above the on-screen keyboard. With edge-to-edge
// on Android 15 the page doesn't always shrink, so we lift sheets and scroll ourselves.
const vv = window.visualViewport;
const typingField = (el) => el?.matches?.("input:not([type=checkbox]):not([type=radio]):not([type=file]):not([type=range]), textarea, select, [contenteditable]");
function keepFieldVisible() {
  const el = document.activeElement;
  if (!typingField(el)) return;
  const bottom = vv ? vv.height + vv.offsetTop : innerHeight;
  const r = el.getBoundingClientRect();
  if (r.bottom > bottom - 16 || r.top < 8) el.scrollIntoView({ block: r.height > bottom / 2 ? "start" : "center", behavior: "smooth" });
}
function onViewport() {
  const kb = vv ? Math.max(0, Math.round(innerHeight - vv.height - vv.offsetTop)) : 0;
  document.documentElement.style.setProperty("--kb", `${kb}px`);
  document.body.classList.toggle("kb-open", kb > 80 || (vv && vv.height < screen.height * 0.6 && typingField(document.activeElement)));
  keepFieldVisible();
}
vv?.addEventListener("resize", onViewport);
document.addEventListener("focusin", (e) => { if (typingField(e.target)) setTimeout(onViewport, 320); });
document.addEventListener("focusout", () => setTimeout(onViewport, 120));

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && focus.running) { requestWake(); updateFocus(); }
  if (!syncInfo.connected || !driveAvailable()) return;
  if (document.visibilityState === "visible" && Date.now() - (syncInfo.lastSync || 0) > 2 * 60e3) runSync("resume");
  if (document.visibilityState === "hidden" && syncTimer) runSync("pause"); // send waiting changes before Android pauses the app
});

// The web version starts dark; the Android app follows the phone. Either can be changed in Profile.
const themeSetting = () => state.settings.theme || (native() ? "system" : "dark");
const darkQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
function applyTheme() {
  const t = themeSetting();
  const dark = t === "dark" || (t === "system" && !!darkQuery?.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? (native() ? "#0B0B12" : "#0A0A0A") : "#F7F7FB");
}
darkQuery?.addEventListener?.("change", applyTheme);

(async function init() {
  try { if (navigator.storage?.persist) navigator.storage.persist(); } catch {}
  if (!native() && "serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("sw.js").catch((e) => console.warn("Offline mode is off:", e));
  }
  document.documentElement.classList.toggle("web", !native());
  await load();
  applyTheme();
  render();
  initChat({
    ready: () => currentAi().ready,
    hidden: () => document.body.classList.contains("focus-mode"),
    config: () => aiConfig(),
    context: pageContext,
    icon,
    copy: (t) => copyText(t).then((ok) => toast(ok ? "Copied" : "Couldn't copy")),
  });
  try { if (await ensureBuiltinPlans()) render(); } catch (e) { console.warn(e); }
  loadAiKeys().then(() => { refreshChat(); if (/^#\/(settings|new-plan|lesson)/.test(location.hash)) render(); });
  await refreshSyncInfo();
  if (location.hash === "#/settings") render();
  if (syncInfo.connected && driveAvailable()) runSync("open");
})();
