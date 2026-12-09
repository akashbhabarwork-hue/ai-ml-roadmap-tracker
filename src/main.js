import { marked } from "marked";
import roadmap from "./roadmap.json";
import * as db from "./db.js";
import { Recorder, extForMime } from "./recorder.js";
import { exportBackup, restoreBackup, shareBlob } from "./backup.js";

// ---------- config ----------
const DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const DAY_NAMES = { Mon: "Monday", Tue: "Tuesday", Wed: "Wednesday", Thu: "Thursday", Fri: "Friday", Sat: "Saturday", Sun: "Sunday" };
const STATUSES = ["Not started", "In progress", "Done"];
const RUBRIC = [
  ["Explain", "Explain each Wednesday concept aloud in 2 min, no notes, with an example"],
  ["Derive", "Reproduce the week's key formula or diagram on blank paper"],
  ["Implement", "Saturday project runs from a clean clone; you wrote every line you kept"],
  ["Code under time", "Both Tuesday problem types solved again on Sunday in time, no hints"],
  ["Interview answers", "At least 5 of 7 questions graded 4/5+ by the AI grader"],
  ["Communication", "Audio is structured (problem → approach → result → limits), few fillers"],
];
const RUBRIC_PASS = 8;
const BACKUP_REMINDER_DAYS = 7;
const NOTE_SAVE_DELAY_MS = 400;
const WEEKS = roadmap.weeks;

// ---------- state ----------
const state = { settings: {}, progress: {}, notes: [], projects: [], recordings: [] };
let objectUrls = [];
let noteSaveTimer = null;
const recorder = new Recorder();
let recTimer = null;
let recContext = null;
let recResult = null;

// ---------- helpers ----------
const $ = (sel) => document.querySelector(sel);
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const mdi = (s) => marked.parseInline(s || "");
const mdb = (s) => marked.parse(s || "");
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const fmtDate = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
const fmtDateTime = (iso) =>
  new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const fmtDur = (s) => `${Math.floor((s || 0) / 60)}:${String((s || 0) % 60).padStart(2, "0")}`;
const icon = (name) => `<svg class="ic" aria-hidden="true"><use href="#i-${name}"/></svg>`;

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove("show"), 2600);
}

function startOfDay(d) {
  const x = new Date(d);
  x.setHours(0, 0, 0, 0);
  return x;
}

function mondayOf(d) {
  const x = startOfDay(d);
  x.setDate(x.getDate() - ((x.getDay() + 6) % 7));
  return x;
}

function toInputDate(d) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

// ---------- persistence ----------
async function load() {
  state.settings = (await db.get("kv", "settings")) || {};
  state.progress = (await db.get("kv", "progress")) || {};
  state.notes = await db.getAll("notes");
  state.projects = await db.getAll("projects");
  state.recordings = await db.getAll("recordings");
  if (!state.settings.seeded) {
    for (const w of WEEKS) {
      if (!w.project || state.projects.some((p) => p.id === `w${w.week}`)) continue;
      const p = {
        id: `w${w.week}`,
        title: (([t]) => t.charAt(0).toUpperCase() + t.slice(1))([w.project.title.replace(/`/g, "")]),
        week: w.week,
        status: "Not started",
        requirements: w.project.items,
        repoUrl: "",
        results: "",
        notes: "",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      };
      await db.put("projects", p);
      state.projects.push(p);
    }
    state.settings.seeded = true;
    await saveSettings();
  }
}

const saveSettings = () => db.put("kv", state.settings, "settings");
const saveProgress = () => db.put("kv", state.progress, "progress");

// ---------- progress maths ----------
function projectFor(week) {
  return state.projects.find((p) => p.id === `w${week}`);
}

function weekItems(w) {
  const n = w.week;
  const items = w.days.map((d) => !!state.progress[`w${n}.day.${d.day}`]);
  if (w.project) items.push(projectFor(n)?.status === "Done");
  w.sunday.forEach((_, i) => items.push(!!state.progress[`w${n}.sun.${i}`]));
  items.push(!!state.progress[`w${n}.pass`]);
  return items;
}

function weekPct(w) {
  const items = weekItems(w);
  return Math.round((items.filter(Boolean).length / items.length) * 100);
}

function overallPct() {
  let done = 0;
  let total = 0;
  for (const w of WEEKS) {
    const items = weekItems(w);
    done += items.filter(Boolean).length;
    total += items.length;
  }
  return Math.round((done / total) * 100);
}

function rubricScore(n) {
  const r = state.progress[`w${n}.rubric`];
  if (!r || !r.some((v) => v !== null && v !== undefined)) return null;
  return r.reduce((a, v) => a + (v || 0), 0);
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

function progressBar(pct) {
  return `<div class="bar"><span style="width:${pct}%"></span></div>`;
}

// ---------- views ----------
const routes = [
  [/^#\/today$/, viewToday, "today"],
  [/^#\/plan$/, viewPlan, "plan"],
  [/^#\/week\/(\d+)$/, viewWeek, "plan"],
  [/^#\/notes$/, viewNotes, "notes"],
  [/^#\/note\/(.+)$/, viewNote, "notes"],
  [/^#\/projects$/, viewProjects, "projects"],
  [/^#\/project\/(.+)$/, viewProject, "projects"],
  [/^#\/audio$/, viewAudio, "audio"],
  [/^#\/settings$/, viewSettings, ""],
  [/^#\/guide$/, viewGuide, ""],
];

function render() {
  objectUrls.forEach((u) => URL.revokeObjectURL(u));
  objectUrls = [];
  const hash = location.hash || "#/today";
  for (const [re, fn, tab] of routes) {
    const m = hash.match(re);
    if (m) {
      const { title, html, back } = fn(...m.slice(1));
      $("#title").textContent = title;
      $("#back").hidden = !back;
      $("#back").dataset.href = back || "";
      $("#view").innerHTML = html;
      document.querySelectorAll(".tabbar a").forEach((a) => a.classList.toggle("active", a.dataset.tab === tab));
      hydrateAudio();
      return;
    }
  }
  location.hash = "#/today";
}

function backupBanner() {
  const last = state.settings.lastBackup;
  const hasData = state.notes.length || state.recordings.length || Object.keys(state.progress).length;
  if (!hasData) return "";
  const days = last ? Math.floor((Date.now() - new Date(last)) / 86400000) : null;
  if (days !== null && days < BACKUP_REMINDER_DAYS) return "";
  return `<div class="banner">${icon("cloud")}<div><b>${last ? `Last Drive backup ${days} days ago` : "Not backed up yet"}</b><br>Save a copy to Google Drive so nothing is lost.</div><button class="btn small" data-action="backup">Back up</button></div>`;
}

function viewToday() {
  const pos = position();
  if (!pos) {
    const def = toInputDate(mondayOf(new Date()));
    return {
      title: "Roadmap Tracker",
      html: `<div class="card hero"><h2>Welcome, let's set up your 12 weeks</h2>
        <p>Pick the Monday you start (or started) Week 1. The app works out your current week and day from it. You can change it later in Settings.</p>
        <label class="field"><span>Week 1 starts</span><input type="date" id="startInput" value="${def}"></label>
        <button class="btn primary" data-action="saveStart">Start the roadmap</button></div>`,
    };
  }
  const w = WEEKS[pos.week - 1];
  const n = w.week;
  let todayCard = "";
  if (pos.before) {
    todayCard = `<div class="card"><h3>Starts in ${pos.daysUntil} day${pos.daysUntil > 1 ? "s" : ""}</h3><p>Preview Week 1 meanwhile.</p></div>`;
  } else {
    const row = w.days.find((d) => d.day === pos.day);
    if (row) {
      const key = `w${n}.day.${row.day}`;
      todayCard = `<div class="card today">
        <div class="eyebrow">${DAY_NAMES[row.day]} · 40 min</div>
        <label class="check big"><input type="checkbox" data-action="toggle" data-key="${key}" ${state.progress[key] ? "checked" : ""}><span>${mdi(row.topic)}</span></label>
        <div class="tasks">${mdi(row.tasks)}</div></div>`;
    } else if (pos.day === "Sat" && w.project) {
      const p = projectFor(n);
      todayCard = `<div class="card today"><div class="eyebrow">Saturday · project day (~2 h)</div>
        <h3>${mdi(w.project.title)}</h3><ul>${w.project.items.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul>
        <div class="row"><a class="btn" href="#/project/${p.id}">Open project</a>
        <button class="btn primary" data-action="record" data-title="Week ${n} project explanation" data-ltype="project" data-lid="${p.id}" data-week="${n}">${icon("mic")} Record explanation</button></div></div>`;
    } else {
      todayCard = `<div class="card today"><div class="eyebrow">Sunday · review (30 min), then rest</div>
        ${w.sunday.map((s, i) => checkRow(`w${n}.sun.${i}`, s)).join("")}
        <button class="btn primary" data-action="journal" data-week="${n}">${icon("note")} Write this week's journal</button></div>`;
    }
  }
  const status = pos.after ? "Roadmap complete. Keep reviewing" : `Week ${n} of 12${pos.before ? "" : ` · ${DAY_NAMES[pos.day]}`}`;
  return {
    title: "Today",
    html: `${backupBanner()}
      <div class="eyebrow">${status}</div>
      <h2 class="week-title">${esc(w.title)}</h2>
      ${todayCard}
      <div class="quick">
        <button class="qa" data-action="record" data-title="Week ${n} practice" data-ltype="week" data-lid="w${n}" data-week="${n}">${icon("mic")}<span>Record</span></button>
        <button class="qa" data-action="newNote" data-week="${n}">${icon("note")}<span>Note</span></button>
        <a class="qa" href="#/week/${n}">${icon("list")}<span>Full week</span></a>
      </div>
      <div class="card stats">
        <div><div class="stat">${weekPct(w)}%</div><div class="muted">Week ${n}</div>${progressBar(weekPct(w))}</div>
        <div><div class="stat">${overallPct()}%</div><div class="muted">All 12 weeks</div>${progressBar(overallPct())}</div>
      </div>
      ${scoreHistory()}`,
  };
}

function scoreHistory() {
  const scores = WEEKS.map((w) => rubricScore(w.week));
  if (!scores.some((s) => s !== null)) return "";
  return `<div class="card"><h3>Weekly rubric scores</h3><div class="spark">${scores
    .map(
      (s, i) =>
        `<div class="sbar ${s !== null && s >= RUBRIC_PASS ? "ok" : ""}" title="Week ${i + 1}: ${s ?? "–"}/12"><span style="height:${((s || 0) / 12) * 100}%"></span><small>${i + 1}</small></div>`
    )
    .join("")}</div><p class="muted">8+ out of 12 means the week is understood.</p></div>`;
}

function checkRow(key, label) {
  return `<label class="check"><input type="checkbox" data-action="toggle" data-key="${key}" ${state.progress[key] ? "checked" : ""}><span>${mdi(label)}</span></label>`;
}

function viewPlan() {
  const pos = position();
  const phases = { 1: "Phase 1 · Foundations", 5: "Phase 2 · Deep learning & CV", 9: "Phase 3 · LLMs & systems", 12: "Interview week" };
  const html = WEEKS.map((w) => {
    const pct = weekPct(w);
    const score = rubricScore(w.week);
    const current = pos && !pos.after && pos.week === w.week;
    return `${phases[w.week] ? `<div class="section-label">${phases[w.week]}</div>` : ""}
      <a class="card week-row ${current ? "current" : ""}" href="#/week/${w.week}">
        <div class="wnum">${w.week}</div>
        <div class="wbody"><div class="wtitle">${esc(w.title)}</div>${progressBar(pct)}
          <div class="muted small">${pct}% done${score !== null ? ` · rubric ${score}/12` : ""}${current ? " · this week" : ""}</div></div>
      </a>`;
  }).join("");
  return { title: "12-week plan", html };
}

function viewWeek(numStr) {
  const n = Number(numStr);
  const w = WEEKS[n - 1];
  if (!w) return viewPlan();
  const recCount = (lid) => state.recordings.filter((r) => r.linkId === lid).length;
  const days = w.days
    .map((d) => {
      const key = `w${n}.day.${d.day}`;
      return `<div class="day ${state.progress[key] ? "done" : ""}">
        <label class="check"><input type="checkbox" data-action="toggle" data-key="${key}" ${state.progress[key] ? "checked" : ""}>
        <span><b>${d.day}</b> · ${mdi(d.topic)}</span></label>
        <div class="tasks">${mdi(d.tasks)}</div></div>`;
    })
    .join("");
  let project = "";
  if (w.project) {
    const p = projectFor(n);
    project = `<div class="card"><div class="eyebrow">Saturday project</div><h3>${mdi(w.project.title)}</h3>
      <ul>${w.project.items.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul>
      <div class="row">${statusSelect(p)}<a class="btn" href="#/project/${p.id}">Open</a>
      <button class="btn" data-action="record" data-title="Week ${n} project explanation" data-ltype="project" data-lid="${p.id}" data-week="${n}">${icon("mic")} ${recCount(p.id) || ""}</button></div></div>`;
  }
  const sunday = w.sunday.length
    ? `<div class="card"><div class="eyebrow">Sunday checklist</div>${w.sunday.map((s, i) => checkRow(`w${n}.sun.${i}`, s)).join("")}
       <button class="btn" data-action="journal" data-week="${n}">${icon("note")} Write journal</button></div>`
    : "";
  const questions = w.questions.length
    ? `<div class="card"><div class="eyebrow">Interview questions · rate your confidence, record answers</div>${w.questions
        .map((q, i) => {
          const key = `w${n}.q.${i}`;
          const lid = `q:${n}.${i}`;
          const conf = state.progress[key] || 0;
          const c = recCount(lid);
          return `<div class="question"><div>${i + 1}. ${mdi(q)}</div><div class="row">
            <div class="seg">${[1, 2, 3, 4, 5]
              .map((v) => `<button class="${conf >= v ? "on" : ""}" data-action="conf" data-key="${key}" data-val="${v}" aria-label="Confidence ${v}">${v}</button>`)
              .join("")}</div>
            <button class="btn small" data-action="record" data-title="W${n} Q${i + 1}: ${esc(q.replace(/`/g, "").slice(0, 60))}" data-ltype="question" data-lid="${lid}" data-week="${n}">${icon("mic")}${c ? ` ${c}` : ""}</button></div></div>`;
        })
        .join("")}</div>`
    : "";
  const r = state.progress[`w${n}.rubric`] || [];
  const score = rubricScore(n);
  const rubric = `<div class="card"><div class="eyebrow">Sunday evaluation rubric</div>${RUBRIC.map(
    ([name, desc], i) => `<div class="rubric"><div><b>${name}</b><div class="muted small">${desc}</div></div>
      <div class="seg">${[0, 1, 2]
        .map((v) => `<button class="${r[i] === v ? "on" : ""}" data-action="rubric" data-week="${n}" data-idx="${i}" data-val="${v}">${v}</button>`)
        .join("")}</div></div>`
  ).join("")}
    <div class="score ${score !== null && score >= RUBRIC_PASS ? "ok" : ""}">Score: ${score ?? "–"}/12 ${score === null ? "" : score >= RUBRIC_PASS ? "· understood" : "· repeat weak rows next week"}</div></div>`;
  const extra = w.extra ? `<div class="card prose">${mdb(w.extra)}</div>` : "";
  return {
    title: `Week ${n}`,
    back: "#/plan",
    html: `<h2 class="week-title">${esc(w.title)}</h2>
      <div class="pct">${progressBar(weekPct(w))}<span class="muted small">${weekPct(w)}% done</span></div>
      <div class="card"><div class="eyebrow">Objectives</div><p>${mdi(w.objectives)}</p></div>
      <div class="card"><div class="eyebrow">Daily schedule</div>${days}</div>
      ${project}${extra}${sunday}${questions}${rubric}
      <div class="card"><div class="eyebrow">Skills by end of week</div><p>${mdi(w.skills)}</p>
        <div class="eyebrow">Pass if</div>${checkRow(`w${n}.pass`, w.pass)}</div>
      <div class="row nav"><a class="btn" href="#/week/${Math.max(1, n - 1)}">‹ Week ${Math.max(1, n - 1)}</a><a class="btn" href="#/week/${Math.min(12, n + 1)}">Week ${Math.min(12, n + 1)} ›</a></div>`,
  };
}

function statusSelect(p) {
  return `<select class="status s${STATUSES.indexOf(p.status)}" data-change="status" data-id="${p.id}">${STATUSES.map(
    (s) => `<option ${p.status === s ? "selected" : ""}>${s}</option>`
  ).join("")}</select>`;
}

function weekSelect(attr, value) {
  return `<select ${attr}><option value="">No week</option>${WEEKS.map(
    (w) => `<option value="${w.week}" ${Number(value) === w.week ? "selected" : ""}>Week ${w.week}</option>`
  ).join("")}</select>`;
}

function viewNotes() {
  const q = (state.notesQuery || "").toLowerCase();
  const notes = [...state.notes]
    .filter((n) => !q || (n.title + " " + n.body).toLowerCase().includes(q))
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  return {
    title: "Notes",
    html: `<div class="row"><input class="search" type="search" placeholder="Search notes" value="${esc(state.notesQuery || "")}" data-input="noteSearch">
      <button class="btn primary" data-action="newNote">${icon("plus")} New</button></div>
      <div id="noteList">${notesList(notes)}</div>`,
  };
}

function notesList(notes) {
  if (!notes.length) return `<div class="empty">No notes yet. Your Sunday journal entries and concept summaries live here.</div>`;
  return notes
    .map(
      (n) => `<a class="card note-row" href="#/note/${n.id}"><div class="wtitle">${esc(n.title || "Untitled")}</div>
      <div class="muted small">${n.week ? `Week ${n.week} · ` : ""}${fmtDateTime(n.updatedAt)}</div>
      <div class="snippet">${esc((n.body || "").slice(0, 140))}</div></a>`
    )
    .join("");
}

function viewNote(id) {
  const n = state.notes.find((x) => x.id === id);
  if (!n) return viewNotes();
  return {
    title: "Note",
    back: "#/notes",
    html: `<input class="title-input" placeholder="Title" value="${esc(n.title)}" data-input="note" data-field="title" data-id="${n.id}">
      <div class="row">${weekSelect(`data-change="noteWeek" data-id="${n.id}"`, n.week)}
        <button class="btn small" data-action="template" data-id="${n.id}">Journal template</button>
        <button class="btn small danger" data-action="deleteNote" data-id="${n.id}">${icon("trash")}</button></div>
      <textarea class="editor" placeholder="Write in your own words…" data-input="note" data-field="body" data-id="${n.id}">${esc(n.body)}</textarea>
      <div class="muted small" id="saved">Saved automatically</div>`,
  };
}

function viewProjects() {
  const sorted = [...state.projects].sort((a, b) => (a.week || 99) - (b.week || 99) || a.createdAt.localeCompare(b.createdAt));
  const done = state.projects.filter((p) => p.status === "Done").length;
  return {
    title: "Projects",
    html: `<div class="row"><div class="muted">${done} of ${state.projects.length} done</div>
      <button class="btn primary" data-action="newProject">${icon("plus")} New</button></div>
      ${sorted
        .map(
          (p) => `<a class="card week-row" href="#/project/${p.id}"><div class="wnum">${p.week || "•"}</div>
        <div class="wbody"><div class="wtitle">${esc(p.title)}</div><div class="muted small"><span class="chip s${STATUSES.indexOf(p.status)}">${p.status}</span>
        ${p.repoUrl ? " · repo linked" : ""}${state.recordings.some((r) => r.linkId === p.id) ? " · audio" : ""}</div></div></a>`
        )
        .join("")}`,
  };
}

function viewProject(id) {
  const p = state.projects.find((x) => x.id === id);
  if (!p) return viewProjects();
  const recs = state.recordings.filter((r) => r.linkId === p.id).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  return {
    title: "Project",
    back: "#/projects",
    html: `<input class="title-input" value="${esc(p.title)}" data-input="project" data-field="title" data-id="${p.id}">
      <div class="row">${statusSelect(p)}${weekSelect(`data-change="projectWeek" data-id="${p.id}"`, p.week)}</div>
      ${p.requirements?.length ? `<div class="card"><div class="eyebrow">Brief</div><ul>${p.requirements.map((i) => `<li>${mdi(i)}</li>`).join("")}</ul></div>` : ""}
      <label class="field"><span>GitHub / repo link</span><input type="url" placeholder="https://github.com/…" value="${esc(p.repoUrl)}" data-input="project" data-field="repoUrl" data-id="${p.id}"></label>
      ${p.repoUrl ? `<a class="link" href="${esc(p.repoUrl)}" target="_blank" rel="noopener">Open repo ↗</a>` : ""}
      <label class="field"><span>Results (numbers, tables, what worked)</span><textarea rows="5" data-input="project" data-field="results" data-id="${p.id}">${esc(p.results)}</textarea></label>
      <label class="field"><span>Notes, bugs, what I'd change</span><textarea rows="6" data-input="project" data-field="notes" data-id="${p.id}">${esc(p.notes)}</textarea></label>
      <div class="card"><div class="row"><div class="eyebrow">Explanation audio</div>
        <button class="btn primary small" data-action="record" data-title="${esc(p.title)} explanation" data-ltype="project" data-lid="${p.id}" data-week="${p.week || ""}">${icon("mic")} Record</button></div>
        ${recs.length ? recs.map(recRow).join("") : `<div class="muted small">Record a 5–10 min walkthrough of this project.</div>`}</div>
      ${p.id.startsWith("w") ? "" : `<button class="btn danger" data-action="deleteProject" data-id="${p.id}">${icon("trash")} Delete project</button>`}`,
  };
}

function linkLabel(r) {
  if (r.linkType === "project") return state.projects.find((p) => p.id === r.linkId)?.title || "Project";
  if (r.linkType === "question") return `Week ${r.week} interview question`;
  if (r.week) return `Week ${r.week}`;
  return "General";
}

function recRow(r) {
  return `<div class="rec" data-rec="${r.id}"><div class="rec-head"><div><div class="wtitle">${esc(r.title)}</div>
    <div class="muted small">${fmtDateTime(r.createdAt)} · ${fmtDur(r.duration)} · ${esc(linkLabel(r))}</div></div>
    <div class="rec-actions"><button class="icon-btn" data-action="renameRec" data-id="${r.id}" aria-label="Rename">${icon("edit")}</button>
    <button class="icon-btn" data-action="shareRec" data-id="${r.id}" aria-label="Share">${icon("share")}</button>
    <button class="icon-btn" data-action="deleteRec" data-id="${r.id}" aria-label="Delete">${icon("trash")}</button></div></div>
    <audio controls preload="none" data-audio="${r.id}"></audio></div>`;
}

function hydrateAudio() {
  document.querySelectorAll("audio[data-audio]").forEach((el) => {
    const r = state.recordings.find((x) => x.id === el.dataset.audio);
    if (r?.blob) {
      const url = URL.createObjectURL(r.blob);
      objectUrls.push(url);
      el.src = url;
    }
  });
}

function viewAudio() {
  const recs = [...state.recordings].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  const total = recs.reduce((a, r) => a + (r.duration || 0), 0);
  return {
    title: "Recordings",
    html: `<button class="btn primary wide" data-action="record" data-title="Practice recording" data-ltype="general" data-lid="" data-week="${position()?.week || ""}">${icon("mic")} New recording</button>
      <div class="muted small center">${recs.length} recordings · ${fmtDur(total)} total</div>
      ${recs.length ? recs.map(recRow).join("") : `<div class="empty">Record project walkthroughs, interview answers and Friday communication drills.</div>`}`,
  };
}

function viewSettings() {
  const last = state.settings.lastBackup;
  return {
    title: "Settings",
    back: "#/today",
    html: `<div class="card"><h3>Google Drive backup</h3>
      <p class="muted">Saves progress, notes, projects and all recordings into one file. In the share sheet, choose <b>Drive</b> → pick a folder → Save.</p>
      <p class="small">${last ? `Last backup: ${fmtDateTime(last)}` : "No backup yet."}</p>
      <button class="btn primary wide" data-action="backup">${icon("cloud")} Back up to Google Drive</button>
      <button class="btn wide" data-action="restore">Restore from a backup file</button>
      <input type="file" id="restoreInput" accept="application/json,.json" hidden>
      <p class="muted small">Restoring replaces everything on this phone with the backup's contents. Use it on a new phone or after reinstalling.</p></div>
      <div class="card"><h3>Schedule</h3><label class="field"><span>Week 1 starts (Monday)</span>
      <input type="date" id="startInput" value="${esc(state.settings.startDate || "")}"></label>
      <button class="btn" data-action="saveStart">Save</button></div>
      <div class="card"><h3>On this phone</h3><p class="muted">${state.notes.length} notes · ${state.projects.length} projects · ${state.recordings.length} recordings · ${overallPct()}% of roadmap done</p></div>
      <a class="card link-card" href="#/guide">${icon("book")} Roadmap guide, rubric and resources</a>
      <p class="muted small center">Roadmap Tracker 1.0</p>`,
  };
}

function viewGuide() {
  const g = roadmap.guide;
  return {
    title: "Guide",
    back: "#/settings",
    html: Object.values(g)
      .map((s) => `<div class="card prose">${mdb(s)}</div>`)
      .join(""),
  };
}

// ---------- recording sheet ----------
function openRecorder(ctx) {
  recContext = ctx;
  recResult = null;
  $("#recTitle").value = ctx.title || "Recording";
  $("#recTime").textContent = "0:00";
  $("#recBtn").classList.remove("on");
  $("#recBtn").setAttribute("aria-label", "Start recording");
  $("#recHint").textContent = "Tap to start";
  $("#recSave").disabled = true;
  $("#sheet").hidden = false;
}

async function toggleRecording() {
  if (recorder.isRecording) {
    clearInterval(recTimer);
    recResult = await recorder.stop();
    $("#recBtn").classList.remove("on");
    $("#recHint").textContent = "Recorded. Save or discard";
    $("#recSave").disabled = false;
    return;
  }
  try {
    await recorder.start();
  } catch (e) {
    toast(e.name === "NotAllowedError" ? "Microphone permission denied. Allow it in Android settings." : e.message);
    return;
  }
  recResult = null;
  $("#recSave").disabled = true;
  $("#recBtn").classList.add("on");
  $("#recBtn").setAttribute("aria-label", "Stop recording");
  $("#recHint").textContent = "Recording… tap to stop";
  recTimer = setInterval(() => ($("#recTime").textContent = fmtDur(recorder.elapsedSec)), 500);
}

async function saveRecording() {
  if (!recResult) return;
  const r = {
    id: uid(),
    title: $("#recTitle").value.trim() || "Recording",
    blob: recResult.blob,
    mime: recResult.mime,
    duration: recResult.duration,
    createdAt: new Date().toISOString(),
    linkType: recContext.linkType || "general",
    linkId: recContext.linkId || "",
    week: recContext.week ? Number(recContext.week) : null,
  };
  await db.put("recordings", r);
  state.recordings.push(r);
  closeRecorder();
  toast("Recording saved");
  render();
}

function closeRecorder() {
  clearInterval(recTimer);
  recorder.cancel();
  recResult = null;
  $("#sheet").hidden = true;
}

// ---------- actions ----------
async function newNote(week, body = "", title = "") {
  const n = { id: uid(), title, body, week: week ? Number(week) : null, createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
  await db.put("notes", n);
  state.notes.push(n);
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

const actions = {
  async toggle(el) {
    state.progress[el.dataset.key] = el.checked;
    await saveProgress();
    render();
  },
  async conf(el) {
    const key = el.dataset.key;
    const v = Number(el.dataset.val);
    state.progress[key] = state.progress[key] === v ? v - 1 : v;
    await saveProgress();
    render();
  },
  async rubric(el) {
    const key = `w${el.dataset.week}.rubric`;
    const r = state.progress[key] || [null, null, null, null, null, null];
    const v = Number(el.dataset.val);
    r[Number(el.dataset.idx)] = r[Number(el.dataset.idx)] === v ? null : v;
    state.progress[key] = r;
    await saveProgress();
    render();
  },
  async saveStart() {
    const v = $("#startInput").value;
    if (!v) return toast("Pick a date first");
    state.settings.startDate = v;
    await saveSettings();
    toast("Schedule saved");
    location.hash = "#/today";
    render();
  },
  record(el) {
    openRecorder({ title: el.dataset.title, linkType: el.dataset.ltype, linkId: el.dataset.lid, week: el.dataset.week });
  },
  newNote(el) {
    newNote(el.dataset.week);
  },
  journal(el) {
    const w = Number(el.dataset.week);
    newNote(w, journalTemplate(w), `Week ${w} journal`);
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
    const p = { id: uid(), title: "New project", week: null, status: "Not started", requirements: [], repoUrl: "", results: "", notes: "", createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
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
    try {
      await shareBlob(`${safe}.${extForMime(r.mime)}`, r.blob, r.title);
    } catch (e) {
      if (!String(e.message || e).toLowerCase().includes("cancel")) toast("Couldn't share: " + (e.message || e));
    }
  },
  async deleteRec(el) {
    if (!confirm("Delete this recording permanently?")) return;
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
  restore() {
    $("#restoreInput").click();
  },
  recToggle: toggleRecording,
  recSave: saveRecording,
  recClose: closeRecorder,
  back(el) {
    if (el.dataset.href) location.hash = el.dataset.href;
  },
};

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-action]");
  if (!el) return;
  const fn = actions[el.dataset.action];
  if (!fn) return;
  if (el.tagName !== "INPUT") e.preventDefault();
  fn(el);
});

document.addEventListener("change", async (e) => {
  const el = e.target;
  if (el.id === "restoreInput" && el.files?.[0]) {
    if (!confirm("Replace all data on this phone with this backup?")) return (el.value = "");
    try {
      const info = await restoreBackup(await el.files[0].text());
      await load();
      toast(`Restored ${info.notes} notes and ${info.recordings} recordings`);
      location.hash = "#/today";
      render();
    } catch (err) {
      toast("Restore failed: " + err.message);
    }
    el.value = "";
    return;
  }
  const kind = el.dataset.change;
  if (kind === "status") {
    const p = state.projects.find((x) => x.id === el.dataset.id);
    p.status = el.value;
    p.updatedAt = new Date().toISOString();
    await db.put("projects", p);
    render();
  } else if (kind === "noteWeek") {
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
    state.notesQuery = el.value;
    const q = el.value.toLowerCase();
    $("#noteList").innerHTML = notesList(
      [...state.notes].filter((n) => !q || (n.title + " " + n.body).toLowerCase().includes(q)).sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
    );
  } else if (kind === "note" || kind === "project") {
    const list = kind === "note" ? state.notes : state.projects;
    const item = list.find((x) => x.id === el.dataset.id);
    item[el.dataset.field] = el.value;
    item.updatedAt = new Date().toISOString();
    clearTimeout(noteSaveTimer);
    const saved = $("#saved");
    if (saved) saved.textContent = "Saving…";
    noteSaveTimer = setTimeout(async () => {
      await db.put(kind === "note" ? "notes" : "projects", item);
      const s = $("#saved");
      if (s) s.textContent = "Saved";
    }, NOTE_SAVE_DELAY_MS);
  }
});

window.addEventListener("hashchange", () => {
  if (!$("#sheet").hidden) closeRecorder();
  render();
});

(async function init() {
  try {
    if (navigator.storage?.persist) navigator.storage.persist();
  } catch {}
  await load();
  render();
})();
