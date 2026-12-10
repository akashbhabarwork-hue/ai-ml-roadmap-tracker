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
import { exportBackup, restoreBackup, shareBlob } from "./backup.js";
import { scene, mascot, phaseScene } from "./illustrations.js";
import { burst } from "./confetti.js";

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
const XP = { item: 10, project: 25, quizCorrect: 15, recording: 5, note: 3 };
const REMINDER_ID = 101;
const FOCUS_NOTIFY_ID = 202;
const WEEKS = roadmap.weeks;
const TOPICS = { ...topicsP1, ...topicsP2, ...topicsP3 };
const TOPIC_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const RES_KINDS = { doc: ["book", "Read", "b2"], video: ["play", "Watch", "b1"], practice: ["bolt", "Practise", "b3"] };

// ---------- state ----------
const state = { settings: {}, progress: {}, notes: [], projects: [], recordings: [] };
const ui = { planFilter: "all", notesQuery: "", notesWeek: "all", projFilter: "all", audioFilter: "all" };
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
function dateKey(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function ring(pct, size = 112, stroke = 12, color = "url(#ringGrad)") {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return `<svg viewBox="0 0 ${size} ${size}"><defs><linearGradient id="ringGrad"><stop offset="0" stop-color="#FFC845"/><stop offset="1" stop-color="#E79B12"/></linearGradient></defs>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="#F3ECDF" stroke-width="${stroke}"/>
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
  const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  if (!state.settings.seeded) {
    for (const w of WEEKS) {
      if (!w.project || state.projects.some((p) => p.id === `w${w.week}`)) continue;
      const p = { id: `w${w.week}`, title: cap(plain(w.project.title)), week: w.week, status: "Not started", requirements: w.project.items,
        repoUrl: "", results: "", notes: "", createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
      await db.put("projects", p);
      state.projects.push(p);
    }
    state.settings.seeded = true;
    await saveSettings();
  }
  for (const p of state.projects) if (/^[a-z]/.test(p.title)) { p.title = cap(p.title); await db.put("projects", p); }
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
    + (state.progress._quizCorrect || 0) * XP.quizCorrect + state.recordings.length * XP.recording + state.notes.length * XP.note;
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
const headRight = () => `<button class="circle" data-action="reminders" aria-label="Reminders">${icon("bell")}${state.settings.reminder?.on ? '<span class="dot"></span>' : ""}</button>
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
  [/^#\/today$/, viewToday, "today"],
  [/^#\/library$/, viewLibrary, "library"],
  [/^#\/stats$/, viewStats, "stats"],
  [/^#\/plan$/, viewPlan, "library"],
  [/^#\/week\/(\d+)$/, viewWeek, "library"],
  [/^#\/topic\/(\d+)\.(\w{3})$/, viewTopic, "library"],
  [/^#\/notes$/, viewNotes, "library"],
  [/^#\/note\/(.+)$/, viewNote, "library"],
  [/^#\/projects$/, viewProjects, "library"],
  [/^#\/project\/(.+)$/, viewProject, "library"],
  [/^#\/audio$/, viewAudio, "library"],
  [/^#\/settings$/, viewSettings, "profile"],
  [/^#\/guide$/, viewGuide, "profile"],
  [/^#\/quiz$/, viewQuiz, "", true],
  [/^#\/focus$/, viewFocus, "", true],
  [/^#\/drill(?:\/(\d+)\.(\d+))?$/, viewDrill, "", true],
];

function render() {
  const hash = location.hash || "#/today";
  if (!state.settings.startDate && hash !== "#/settings") return renderOnboarding();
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
    document.querySelectorAll(".tabbar a").forEach((a) => a.classList.toggle("active", a.dataset.tab === tab));
    syncPlayerUi();
    return;
  }
  location.hash = "#/today";
}

function renderOnboarding() {
  document.body.classList.add("focus-mode");
  $("#view").innerHTML = `<div class="onboard view-enter">${scene("welcome")}
    <h1>Your 12-week<br>AI/ML Roadmap</h1>
    <p>Daily 40-minute sessions, weekend projects, quizzes and mock drills. Let's set it up.</p>
    <div style="flex:1;min-height:6px"></div>
    <label class="field has-ic"><span>Your name</span>${icon("user")}<input id="nameInput" placeholder="Akash" value="${esc(state.settings.name || "")}"></label>
    <label class="field has-ic"><span>Week 1 starts on (Monday)</span>${icon("calendar")}<input type="date" id="startInput" value="${dateKey(mondayOf(new Date()))}"></label>
    <button class="btn dark wide" data-action="saveStart">Let's go ${icon("arrow")}</button></div>`;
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
    <div class="pills"><span class="pill flame">${icon("flame")} ${streak()}-day streak</span><span class="pill xp">${icon("bolt")} ${xpTotal()} XP</span>${pos.before ? "" : `<span class="pill">${DAY_NAMES[pos.day]}</span>`}</div>
    ${backupBanner()}
    <a class="card hero ${qr ? "done-today" : ""}" href="#/quiz">
      <div class="hero-top"><h2>Daily Quiz</h2><span class="tag">5 min</span></div>
      <p>${qr ? `You scored ${qr.score}/${qr.total} today. Tap to try again.` : `${QUIZ_SIZE} questions from Weeks 1–${Math.max(1, Math.min(11, n))}.<br>Your daily challenge is waiting!`}</p>
      <div class="hero-art">${scene("quiz")}</div>
      <span class="play ${qr ? "done" : ""}">${icon(qr ? "check" : "play")}</span></a>
    ${task}
    <div class="quick">
      <a class="qa" href="#/drill"><span class="bubble b1">${icon("mic")}</span>Mock drill</a>
      <button class="qa" data-action="newNote" data-week="${n}"><span class="bubble b2">${icon("note")}</span>Quick note</button>
      <a class="qa" href="#/week/${n}"><span class="bubble b3">${icon("plan")}</span>Full week</a>
    </div>`;
}

function scoreHistory() {
  const scores = WEEKS.map((w) => rubricScore(w.week));
  if (!scores.some((s) => s !== null)) return "";
  return `<div class="card"><h3>Weekly rubric</h3><div class="spark">${scores.map((s, i) =>
    `<div class="sbar ${s !== null ? "has" : ""} ${s !== null && s >= RUBRIC_PASS ? "ok" : ""}"><span style="height:${((s || 0) / 12) * 100}%"></span><small>${i + 1}</small></div>`).join("")}</div>
    <p class="small muted" style="margin:0">8+ out of 12 means the week stuck.</p></div>`;
}

function viewLibrary() {
  const done = state.projects.filter((p) => p.status === "Done").length;
  const row = (href, cls, ic, title, sub) => `<a href="${href}"><span class="lic ${cls}">${icon(ic)}</span><span class="lt"><b>${title}</b><small>${sub}</small></span>${icon("chev")}</a>`;
  return `${head({ title: "Library", hello: "Everything you've built" })}
    <div class="lib">
      ${row("#/plan", "c1", "plan", "12-week plan", `${overallPct()}% complete · tap a week for daily topics`)}
      ${row("#/notes", "c2", "note", "Notes", `${state.notes.length} note${state.notes.length === 1 ? "" : "s"}`)}
      ${row("#/projects", "c3", "box", "Projects", `${done} of ${state.projects.length} done`)}
      ${row("#/audio", "c4", "mic", "Recordings", `${state.recordings.length} recording${state.recordings.length === 1 ? "" : "s"}`)}
      ${row("#/guide", "c5", "book", "Guide & resources", "Rubric, interview tips, free courses")}
    </div>`;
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
      <div class="stat"><div class="sv"><span style="color:#f97316">${icon("flame")}</span>${streak()}</div><div class="sl">day streak</div></div>
      <div class="stat"><div class="sv"><span style="color:#f59e0b">${icon("bolt")}</span>${xpTotal()}</div><div class="sl">total XP</div></div>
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
    <div class="card"><h3>Week by week</h3><div class="wk-bars">${WEEKS.map((x) => `<a href="#/week/${x.week}"><span class="muted">Week ${x.week}</span>${bar(weekPct(x))}<b>${weekPct(x)}%</b></a>`).join("")}</div></div>
    ${scoreHistory()}`;
}

function viewPlan() {
  const pos = position();
  const filters = [["all", "All", 12], ...PHASES.map((p, i) => [String(i), p.name, p.weeks.length])];
  const list = WEEKS.filter((w) => ui.planFilter === "all" || PHASES[Number(ui.planFilter)].weeks.includes(w.week));
  return `${head({ title: "Plan", back: "#/library" })}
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
      <div class="row stretch"><button class="btn" data-action="topicNote" data-week="${n}" data-day="${day}">${icon("note")} Topic note</button><a class="btn dark" href="#/focus">${icon("timer")} Focus</a></div>
    </div>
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
  const key = row ? `w${w.week}.day.${row.day}` : null;
  return `${head({ title: "Focus", back: "#/today" })}
    <div class="card center"><div class="focus-ring" id="fring">${ring(left / total, 260, 16)}<div class="v"><b id="ftime">${fmtClock(left)}</b><span>${focus.finished ? "Session complete" : focus.running ? "Stay with it" : "Ready when you are"}</span></div></div>
      ${row ? `<div class="small muted" style="margin:-2px 0 14px">${mdi(row.topic)}</div>` : ""}
      <div class="lengths">${FOCUS_LENGTHS.map((m) => `<button class="chip ${focus.minutes === m ? "on" : ""}" data-action="focusLen" data-val="${m}" ${focus.running ? "disabled" : ""}>${m} min</button>`).join("")}</div>
      <div class="row stretch"><button class="btn" data-action="focusReset">Reset</button>
      <button class="btn dark" data-action="focusToggle">${icon(focus.running ? "pause" : "play")} ${focus.running ? "Pause" : left < total ? "Resume" : "Start"}</button></div>
      ${focus.finished && key ? `<button class="btn honey wide" style="margin-top:10px" data-action="toggleDone" data-key="${key}">${icon("check")} ${state.progress[key] ? "Today's task is done" : "Mark today's task done"}</button>` : ""}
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
    <div class="hero-wrap"><div class="card hero"><div class="hero-art"><span class="tag">${state.recordings.length} clips · ${fmtDur(total)}</span>${scene("mic")}</div>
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
    <div class="card"><h3>Google Drive backup</h3>
      <p class="small muted">One file with progress, notes, projects and every recording. In the share sheet choose <b>Drive</b>, pick a folder, save.</p>
      <p class="small">${last ? `Last backup ${fmtDateTime(last)}` : "No backup yet."}</p>
      <div class="stack"><button class="btn dark wide" data-action="backup">${icon("cloud")} Back up to Google Drive</button>
      <button class="btn wide" data-action="restore">Restore from a backup file</button></div>
      <input type="file" id="restoreInput" accept="application/json,.json" hidden>
      <p class="small muted" style="margin:10px 0 0">Restoring replaces everything on this phone.</p></div>
    <div class="card"><h3>Study reminders</h3>
      <div class="setting"><div class="s"><b>Daily reminder</b><div class="small muted">${rem.on ? `Every day at ${rem.time}` : "Off"}</div></div><button class="btn sm" data-action="reminders">Edit</button></div></div>
    <div class="card"><h3>Schedule</h3><label class="field"><span>Week 1 starts (Monday)</span><input type="date" id="startInput" value="${esc(state.settings.startDate || "")}"></label>
      <button class="btn wide" data-action="saveStart">Save schedule</button></div>
    <a class="card" href="#/guide" style="display:flex;gap:12px;align-items:center;font-weight:600">${icon("book")} <span style="flex:1">Guide, rubric and free resources</span>${icon("chev")}</a>
    <p class="small muted center">Roadmap Tracker 1.2 · ${state.notes.length} notes · ${state.projects.length} projects · ${state.recordings.length} recordings</p>`;
}
function viewGuide() {
  return `${head({ title: "Guide", back: "#/library" })}${Object.values(roadmap.guide).map((s) => `<div class="card prose">${mdb(s)}</div>`).join("")}`;
}

// ---------- sheets ----------
function openSheet(html) {
  $("#sheetPanel").innerHTML = `<div class="grab"></div>${html}`;
  $("#sheet").hidden = false;
}
function closeSheet() {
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
    const name = $("#nameInput")?.value.trim();
    if (name) state.settings.name = name;
    await saveSettings();
    toast("Schedule saved");
    location.hash = "#/today";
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
      if (native()) await Browser.open({ url, toolbarColor: "#F7F0E2" });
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
      toast(`Backup ready: ${info.notes} notes, ${info.recordings} recordings`);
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
      releaseWake();
      if (native()) LocalNotifications.cancel({ notifications: [{ id: FOCUS_NOTIFY_ID }] }).catch(() => {});
    } else {
      if (focus.finished || focus.remaining <= 0) { focus.remaining = focus.minutes * 60; focus.finished = false; }
      focus.endsAt = Date.now() + focus.remaining * 1000;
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

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-action]");
  if (e.target === $("#sheet")) return closeSheet();
  if (!el || el.disabled) return;
  const fn = actions[el.dataset.action];
  if (!fn) return;
  e.preventDefault();
  fn(el);
});

document.addEventListener("change", async (e) => {
  const el = e.target;
  if (el.id === "restoreInput" && el.files?.[0]) {
    if (!confirm("Replace all data on this phone with this backup?")) { el.value = ""; return; }
    try {
      const info = await restoreBackup(await el.files[0].text());
      await load();
      toast(`Restored ${info.notes} notes and ${info.recordings} recordings`);
      location.hash = "#/today";
      render();
    } catch (err) { toast("Restore failed: " + err.message); }
    el.value = "";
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
  } else if (kind === "setting") {
    state.settings[el.dataset.field] = el.value;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveSettings, SAVE_DELAY_MS);
  }
});

window.addEventListener("hashchange", () => {
  if (!$("#sheet").hidden) closeSheet();
  if (!location.hash.startsWith("#/quiz")) { clearInterval(quizTimer); if (quiz?.finished) quiz = null; }
  if (!location.hash.startsWith("#/drill") && drill) {
    if (drill.phase === "recording") { recorder.cancel(); clearInterval(drillTimer); }
    drill = null;
  }
  render();
});
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && focus.running) { requestWake(); updateFocus(); }
});

(async function init() {
  try { if (navigator.storage?.persist) navigator.storage.persist(); } catch {}
  await load();
  render();
})();
