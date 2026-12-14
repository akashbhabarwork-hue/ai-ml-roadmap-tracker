import * as db from "./mock-db.js";
import { buildBackup, restoreBackup } from "../../src/backup.js";
import { validatePlan, normalizeSolutions } from "../../src/plan-schema.js";
import { BUILTIN_PLANS, builtinAction, upgradePlan, lessonsDueBy, findBuiltin } from "../../src/builtin-plans.js";
import { chat } from "../../src/ai.js";
import shippedPlan from "../../www/plans/ai-ml-12-week.json";

const bytes = (n, seed) => { const a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = (i * 31 + seed) & 255; return a; };
const sameBytes = async (blob, arr) => { const b = new Uint8Array(await blob.arrayBuffer()); return b.length === arr.length && b.every((v, i) => v === arr[i]); };

async function seed() {
  for (const s of db.storeNames) await db.clear(s);
  await db.put("kv", { name: "Akash", theme: "dark" }, "settings");
  await db.put("kv", { "w1.day.Mon": true, _quizCorrect: 4 }, "progress");
  await db.put("kv", { folderId: "drive-folder-1", email: "me@example.com" }, "sync");
  await db.put("notes", { id: "n1", title: "Backprop", body: "chain rule", updatedAt: "2026-12-01T00:00:00Z" });
  await db.put("projects", { id: "w1", title: "Linear regression", status: "Done" });
  await db.put("plans", { id: "pl1", title: "Rust basics", modules: [] });
  await db.put("recordings", { id: "r1", title: "Explain SGD", mime: "audio/webm", blob: new Blob([bytes(3000, 7)], { type: "audio/webm" }) });
  await db.put("pages", { id: "pg1", title: "Attention notes", linkType: "day", linkId: "3.Mon", mime: "image/jpeg", w: 1200, h: 1600, source: "camera",
    createdAt: "2026-12-11T10:00:00Z", blob: new Blob([bytes(50000, 1)], { type: "image/jpeg" }), thumb: new Blob([bytes(900, 2)], { type: "image/jpeg" }) });
  await db.put("pages", { id: "pg2", title: "", linkType: "lesson", linkId: "pl1:l2", mime: "image/jpeg", w: 800, h: 600, source: "sketch",
    createdAt: "2026-12-11T11:00:00Z", blob: new Blob([bytes(20000, 9)], { type: "image/jpeg" }) });
}

export const suites = {
  "Backup and restore": {
    async roundTrip(check) {
      await seed();
      const text = JSON.stringify(await buildBackup());
      const data = JSON.parse(text);
      check("backup is format 4", data.version === 4);
      check("backup holds both handwritten pages", data.pages.length === 2);
      check("page thumbnails are left out of the backup", data.pages.every((p) => !("thumb" in p) && !("blob" in p) && typeof p.data === "string"));
      check("Drive connection is not in the backup", !text.includes("drive-folder-1"));

      // Change everything on the "phone", then restore the file.
      await db.put("notes", { id: "n2", title: "Made after the backup" });
      await db.remove("pages", "pg1");
      await db.put("kv", { name: "Someone else" }, "settings");
      const info = await restoreBackup(text);
      check("restore reports the page count", info.pages === 2 && info.notes === 1 && info.recordings === 1 && info.plans === 1);
      const pages = await db.getAll("pages");
      const pg1 = pages.find((p) => p.id === "pg1");
      const pg2 = pages.find((p) => p.id === "pg2");
      check("deleted page comes back", !!pg1);
      check("page image bytes survive the round trip", pg1 && await sameBytes(pg1.blob, bytes(50000, 1)) && pg2 && await sameBytes(pg2.blob, bytes(20000, 9)));
      check("page details survive", pg1?.title === "Attention notes" && pg1?.linkType === "day" && pg1?.linkId === "3.Mon" && pg2?.linkId === "pl1:l2" && pg1?.w === 1200);
      check("restored page has its image type", pg1?.blob.type === "image/jpeg");
      const rec = await db.get("recordings", "r1");
      check("recording audio survives", rec && await sameBytes(rec.blob, bytes(3000, 7)));
      check("settings and progress come from the backup", (await db.get("kv", "settings")).name === "Akash" && (await db.get("kv", "progress"))._quizCorrect === 4);
      check("note made after the backup is replaced by the backup", !(await db.get("notes", "n2")) && !!(await db.get("notes", "n1")));
      check("Drive connection on this phone is kept", (await db.get("kv", "sync"))?.folderId === "drive-folder-1");
    },
    async olderBackups(check) {
      await seed();
      const v2 = JSON.parse(JSON.stringify(await buildBackup()));
      v2.version = 2;
      delete v2.pages;
      const info = await restoreBackup(JSON.stringify(v2));
      check("a version 2 backup (no handwritten notes) restores", info.pages === 0 && info.notes === 1 && info.plans === 1);
      check("version 2 restore leaves no pages", (await db.getAll("pages")).length === 0);
      const v1 = { app: "roadmap-tracker", version: 1, settings: { name: "A" }, progress: {}, notes: [{ id: "x", title: "old" }], projects: [], recordings: [] };
      const info1 = await restoreBackup(JSON.stringify(v1));
      check("a version 1 backup restores", info1.notes === 1 && info1.plans === 0 && info1.pages === 0);
    },
    async refusals(check) {
      await seed();
      let msg = "";
      try { await restoreBackup(JSON.stringify({ app: "roadmap-tracker", version: 5 })); } catch (e) { msg = e.message; }
      check("a backup from a newer app version is refused", /newer version/.test(msg));
      check("a refused backup leaves the data alone", (await db.getAll("pages")).length === 2);
      msg = "";
      try { await restoreBackup(JSON.stringify({ app: "other", version: 1 })); } catch (e) { msg = e.message; }
      check("another app's file is refused", /not a Roadmap Tracker backup/.test(msg));
      msg = "";
      const bad = JSON.parse(JSON.stringify(await buildBackup()));
      bad.pages[0].data = "%%%not base64%%%";
      try { await restoreBackup(JSON.stringify(bad)); } catch (e) { msg = e.message || "error"; }
      check("a damaged page image stops the restore before anything is cleared", !!msg && (await db.getAll("notes")).length === 1 && (await db.getAll("pages")).length === 2);
    },
  },
};

import { mergeSnapshots, LOCAL_SETTINGS } from "../../src/sync-merge.js";
const snap = (o = {}) => ({ settings: { values: {}, times: {} }, progress: { values: {}, times: {} }, stores: {}, tombs: {}, ...o });
let n = 0;
const ids = () => `c${++n}`;

suites["Drive sync merge"] = {
  async newestWins(check) {
    const local = snap({ stores: { notes: [{ id: "a", title: "local", _mt: 200 }, { id: "b", title: "old", _mt: 100 }] } });
    const remote = snap({ stores: { notes: [{ id: "a", title: "remote", _mt: 150 }, { id: "b", title: "newer", _mt: 300 }, { id: "c", title: "only remote", _mt: 50 }] } });
    const r = mergeSnapshots(local, remote, { lastSync: 1000, now: 5000, newId: ids });
    const by = Object.fromEntries(r.merged.stores.notes.map((x) => [x.id, x.title]));
    check("newer local edit wins", by.a === "local");
    check("newer Drive edit wins", by.b === "newer");
    check("item only in Drive comes down", by.c === "only remote" && r.local.put.notes.some((x) => x.id === "c"));
    check("phone gets only what changed", r.local.put.notes.map((x) => x.id).sort().join() === "b,c");
    check("Drive copy needs an update", r.changedRemote);
  },
  async deletes(check) {
    const local = snap({ stores: { pages: [{ id: "p1", _mt: 100 }, { id: "p2", _mt: 500 }] }, tombs: {} });
    const remote = snap({ stores: { pages: [] }, tombs: { pages: { p1: 300, p2: 400 } } });
    const r = mergeSnapshots(local, remote, { lastSync: 50, now: 1000 });
    check("a delete made after the last edit removes the page", r.local.del.pages.includes("p1") && !r.merged.stores.pages.some((x) => x.id === "p1"));
    check("an edit made after a delete keeps the page", r.merged.stores.pages.some((x) => x.id === "p2") && !r.local.del.pages.includes("p2"));
    check("the delete is remembered for other phones", r.merged.tombs.pages.p1 === 300 && !("p2" in r.merged.tombs.pages));
    const r2 = mergeSnapshots(snap({ tombs: { notes: { x: 900 } } }), snap({ stores: { notes: [{ id: "x", _mt: 800 }] } }), { now: 1000 });
    check("a delete on this phone reaches Drive", r2.merged.stores.notes.length === 0 && r2.merged.tombs.notes.x === 900);
  },
  async noteConflict(check) {
    n = 0;
    const local = snap({ stores: { notes: [{ id: "a", title: "Plan", body: "phone edit", _mt: 2000 }] } });
    const remote = snap({ stores: { notes: [{ id: "a", title: "Plan", body: "tablet edit", _mt: 2500 }] } });
    const r = mergeSnapshots(local, remote, { lastSync: 1000, now: 3000, newId: ids });
    const notes = r.merged.stores.notes;
    check("both edits kept when a note changed on two phones", notes.length === 2);
    check("newest edit keeps the note", notes.find((x) => x.id === "a")?.body === "tablet edit");
    check("older edit saved as a conflict copy", notes.some((x) => x.id === "c1" && x.body === "phone edit" && /conflict copy/.test(x.title)));
    check("conflict is counted", r.conflicts === 1);
    const quiet = mergeSnapshots(local, snap({ stores: { notes: [{ id: "a", title: "Plan", body: "tablet edit", _mt: 900 }] } }), { lastSync: 1000, now: 3000, newId: ids });
    check("no conflict copy when only one side changed", quiet.merged.stores.notes.length === 1 && quiet.conflicts === 0);
  },
  async settingsAndProgress(check) {
    const local = snap({
      settings: { values: { name: "Akash", theme: "dark", reminder: { on: true }, aiProvider: "claude" }, times: { name: 100, theme: 500, reminder: 50, aiProvider: 50 } },
      progress: { values: { "w1.day.Mon": true, _activity: { "2026-12-01": true }, _study: { "2026-12-01": 600 } }, times: { "w1.day.Mon": 100, _activity: 100, _study: 100 } },
    });
    const remote = snap({
      settings: { values: { name: "Akash B", theme: "light" }, times: { name: 300, theme: 200 } },
      progress: { values: { "w1.day.Tue": true, _activity: { "2026-12-02": true }, _study: { "2026-12-01": 900, "2026-12-02": 60 } }, times: { "w1.day.Tue": 300, _activity: 300, _study: 300 } },
    });
    const r = mergeSnapshots(local, remote, { lastSync: 10, now: 1000 });
    check("newest setting wins key by key", r.merged.settings.values.name === "Akash B" && r.merged.settings.values.theme === "dark");
    check("phone-only settings stay off Drive", LOCAL_SETTINGS.every((k) => !(k in r.merged.settings.values)));
    check("phone-only settings stay on the phone", r.local.settings.values.reminder?.on === true && r.local.settings.values.aiProvider === "claude");
    check("ticks from both phones are kept", r.merged.progress.values["w1.day.Mon"] === true && r.merged.progress.values["w1.day.Tue"] === true);
    check("active days are combined", Object.keys(r.merged.progress.values._activity).length === 2);
    check("study minutes keep the larger count per day", r.merged.progress.values._study["2026-12-01"] === 900 && r.merged.progress.values._study["2026-12-02"] === 60);
  },
  async firstConnect(check) {
    const fresh = snap({ settings: { values: { name: "New phone", startDate: "2026-12-11", theme: "dark" }, times: { name: 9000, startDate: 9000, theme: 9000 } },
      stores: { projects: [{ id: "w1", title: "Seed", status: "Not started", _mt: 1 }], notes: [{ id: "n9", title: "Made on new phone", _mt: 9000 }] } });
    const drive = snap({ settings: { values: { name: "Akash", startDate: "2026-11-01" }, times: { name: 100, startDate: 100 } },
      stores: { projects: [{ id: "w1", title: "Seed", status: "Done", _mt: 500 }], notes: [{ id: "n1", title: "Old note", _mt: 100 }] } });
    const r = mergeSnapshots(fresh, drive, { firstSync: true, now: 10000 });
    check("first connect keeps the start date already in Drive", r.merged.settings.values.startDate === "2026-11-01" && r.merged.settings.values.name === "Akash");
    check("first connect keeps a setting only this phone has", r.merged.settings.values.theme === "dark");
    check("built-in projects never overwrite real progress", r.merged.stores.projects[0].status === "Done");
    check("first connect combines notes from both", r.merged.stores.notes.length === 2);
    const empty = mergeSnapshots(fresh, null, { firstSync: true, now: 10000 });
    check("first connect to an empty Drive uploads this phone's data", empty.merged.settings.values.name === "New phone" && empty.merged.stores.notes.length === 1 && empty.changedRemote);
  },
  async nothingChanged(check) {
    const a = snap({ settings: { values: { b: 1, a: 2 }, times: { a: 1, b: 1 } }, stores: { notes: [{ id: "x", title: "t", _mt: 5 }] } });
    const r1 = mergeSnapshots(a, null, { now: 10 });
    const remote = JSON.parse(JSON.stringify(r1.merged));
    remote.settings.values = { a: 2, b: 1 }; // same data, keys in another order
    const r2 = mergeSnapshots(a, remote, { lastSync: 10, now: 20 });
    check("a second sync with no changes uploads nothing", !r2.changedRemote && Object.values(r2.local.put).every((x) => !x.length));
  },
};

const tinyPlan = (version, extra = {}) => ({
  title: "Tiny plan", builtinId: "tiny", version, startDate: "2026-12-14",
  modules: [{ title: "Week 1", lessons: [
    { title: "Mon", date: "2026-12-14", content: "v" + version, quiz: [{ q: "1+1?", options: ["2", "3"], answer: 0 }] },
    { title: "Tue", date: "2026-12-15", content: "v" + version, solutions: [{ title: "s", kind: "ml", code: "print(1)" }] },
  ] }],
  ...extra,
});

suites["Built-in plan and solutions"] = {
  normalizeSolutions(check) {
    const warnings = [];
    const out = normalizeSolutions([
      { title: "Two Sum", kind: "DSA", approach: "Hash map", code: "x = 1\r\n", complexity: "O(n)", url: "https://leetcode.com/problems/two-sum/" },
      { title: "Bad link", kind: "weird", approach: "Only words", url: "javascript:alert(1)" },
      { title: "Empty" },
      "not an object",
    ], "s", warnings);
    check("keeps solutions with code or an approach", out.length === 2);
    check("lowercases a known kind and maps unknown kinds to other", out[0].kind === "dsa" && out[1].kind === "other");
    check("normalises line endings and trims trailing space in code", out[0].code === "x = 1");
    check("drops unsafe links", out[0].url.startsWith("https://") && out[1].url === "");
    check("warns about each skipped entry", warnings.length === 2);
  },
  shippedPlanValidates(check) {
    const { plan, errors } = validatePlan(shippedPlan);
    check("the shipped 12-week plan validates", !!plan && !errors.length, errors.join("; "));
    if (!plan) return;
    const lessons = plan.modules.flatMap((m) => m.lessons);
    const sols = lessons.flatMap((l) => l.solutions);
    check("it has 12 weeks", plan.modules.length === 12);
    check("it keeps its built-in id, version and start date", plan.builtinId === "ai-ml-12w" && plan.version >= 1 && plan.startDate === "2026-12-14");
    check("every solution survives validation (60 ML, 143 DSA)", sols.filter((x) => x.kind === "ml").length === 60 && sols.filter((x) => x.kind === "dsa").length === 143);
    check("the first lesson is dated Mon 14 Dec 2026", lessons[0].date === "2026-12-14");
    check("lesson dates never go backwards", lessons.every((l, i) => !i || !l.date || !lessons[i - 1].date || l.date >= lessons[i - 1].date));
    check("the plan file is listed as a built-in plan", BUILTIN_PLANS.some((b) => b.builtinId === plan.builtinId));
  },
  installAndRemove(check) {
    const entry = { builtinId: "tiny", title: "Tiny plan" };
    const shipped = validatePlan(tinyPlan(1)).plan;
    check("installs when the phone has never had it", builtinAction([], {}, entry, shipped).action === "install");
    check("doesn't reinstall after the user removed it", builtinAction([], { tiny: "removed" }, entry, shipped).action === "none");
    check("doesn't reinstall after it was deleted", builtinAction([], { tiny: 1 }, entry, shipped).action === "none");
    const installed = { ...shipped, id: "builtin-tiny" };
    check("does nothing when the same version is installed", builtinAction([installed], { tiny: 1 }, entry, shipped).action === "none");
    const manual = { ...shipped, builtinId: undefined, id: "imported-1" };
    check("finds an earlier manual import by title", findBuiltin([manual], entry)?.id === "imported-1");
    check("upgrades an earlier manual import in place", builtinAction([manual], {}, entry, shipped).action === "upgrade");
  },
  upgradeKeepsProgress(check) {
    const entry = { builtinId: "tiny", title: "Tiny plan" };
    const v1 = validatePlan(tinyPlan(1)).plan;
    const mine = { ...v1, id: "builtin-tiny", createdAt: "2026-12-14T00:00:00Z", progress: { m1l1: { done: true } } };
    mine.modules[0].lessons[0] = { ...mine.modules[0].lessons[0], aiNotes: "my notes", quiz: [...mine.modules[0].lessons[0].quiz, { q: "extra", options: ["a", "b"], answer: 1 }] };
    const v2 = validatePlan(tinyPlan(2)).plan;
    const res = builtinAction([mine], { tiny: 1 }, entry, v2);
    check("a newer shipped version triggers an upgrade", res.action === "upgrade");
    const up = res.plan || upgradePlan(mine, v2);
    const l1 = up.modules[0].lessons[0];
    check("keeps the plan id and progress", up.id === "builtin-tiny" && up.progress?.m1l1?.done === true);
    check("takes the new lesson text and version", l1.content === "v2" && up.version === 2);
    check("keeps the user's AI notes", l1.aiNotes === "my notes");
    check("keeps the user's longer quiz", l1.quiz.length === 2);
    check("brings in solutions", up.modules[0].lessons[1].solutions.length === 1);
  },
  lessonsDueBy(check) {
    const plan = validatePlan(tinyPlan(1)).plan;
    check("none due the day before the start", lessonsDueBy(plan, "2026-12-13") === 0);
    check("one due on the first day", lessonsDueBy(plan, "2026-12-14") === 1);
    check("all due later", lessonsDueBy(plan, "2027-01-01") === 2);
    const undated = validatePlan({ title: "x", modules: [{ title: "w", lessons: [{ title: "a" }] }] }).plan;
    check("null for a plan without dates", lessonsDueBy(undated, "2026-12-14") === null);
  },
};

suites["Ask AI chat"] = {
  async messageCleaning(check) {
    const realFetch = globalThis.fetch;
    let sent = null;
    globalThis.fetch = async (url, opts) => {
      sent = { url, body: JSON.parse(opts.body), headers: opts.headers };
      return { status: 200, text: async () => JSON.stringify({ choices: [{ message: { content: "Hi there" }, finish_reason: "stop" }] }) };
    };
    try {
      const cfg = { provider: "custom", baseUrl: "https://llm.example.test/v1/", model: "m" };
      const reply = await chat(cfg, { system: "Be brief.", messages: [
        { role: "assistant", content: "Hello! Ask me anything." },
        { role: "user", content: "What is PSI?" },
        { role: "user", content: "  " },
        { role: "user", content: "And KS?" },
      ] });
      check("returns the reply text", reply === "Hi there");
      check("uses the base URL without a doubled slash", sent.url === "https://llm.example.test/v1/chat/completions");
      const msgs = sent.body.messages;
      check("puts the system prompt first", msgs[0].role === "system" && msgs[0].content === "Be brief.");
      check("drops a leading assistant greeting and empty messages, and merges consecutive user turns",
        msgs.length === 2 && msgs[1].role === "user" && msgs[1].content === "What is PSI?\n\nAnd KS?");
      let threw = false;
      try { await chat(cfg, { messages: [{ role: "assistant", content: "hi" }] }); } catch (e) { threw = /question/i.test(e.message); }
      check("refuses to send when there is no user question", threw);
    } finally {
      globalThis.fetch = realFetch;
    }
  },
};

// ---------- your materials and Code lab in backups ----------
import { BACKUP_FILE_LIMIT } from "../../src/backup.js";
suites["Materials and code in backups"] = {
  async filesRoundTrip(check) {
    await seed();
    await db.put("files", { id: "f1", title: "Lecture slides", kind: "pdf", name: "slides.pdf", mime: "application/pdf", size: 40000, stored: true,
      blob: new Blob([bytes(40000, 3)], { type: "application/pdf" }), linkType: "day", linkId: "2.Tue", marks: [], note: "read p4" });
    await db.put("files", { id: "f2", title: "StatQuest", kind: "youtube", url: "https://www.youtube.com/watch?v=abcdefghijk", stored: false,
      linkType: "lesson", linkId: "pl1:l1", marks: [{ t: 95, text: "gradient" }], note: "" });
    await db.put("snippets", { id: "s1", lang: "python", title: "Softmax", code: "print(1)", orig: "", stdin: "" });
    const data = JSON.parse(JSON.stringify(await buildBackup()));
    check("the backup holds files and snippets", data.files.length === 2 && data.snippets.length === 1 && data.filesLeftOut === 0);
    check("a stored file goes in as data, a link without", typeof data.files.find((f) => f.id === "f1").data === "string" && !("data" in data.files.find((f) => f.id === "f2")));
    check("no raw blobs in the backup", data.files.every((f) => !("blob" in f)));
    await db.remove("files", "f1");
    await db.remove("snippets", "s1");
    const info = await restoreBackup(JSON.stringify(data));
    check("restore counts files and snippets", info.files === 2 && info.snippets === 1);
    const f1 = await db.get("files", "f1");
    check("file bytes survive the round trip", f1 && await sameBytes(f1.blob, bytes(40000, 3)) && f1.blob.type === "application/pdf");
    check("file details survive", f1?.linkId === "2.Tue" && f1?.note === "read p4" && (await db.get("files", "f2"))?.marks[0].t === 95);
    check("snippet survives", (await db.get("snippets", "s1"))?.code === "print(1)");
  },
  async bigFiles(check) {
    await seed();
    const big = new Blob([new Uint8Array(BACKUP_FILE_LIMIT + 10)], { type: "video/mp4" });
    await db.put("files", { id: "v1", title: "Long lecture", kind: "video", name: "lec.mp4", mime: "video/mp4", size: big.size, stored: true, blob: big, marks: [] });
    const text = JSON.stringify(await buildBackup());
    const data = JSON.parse(text);
    check("a file over 20 MB is left out of the backup", data.filesLeftOut === 1 && !("data" in data.files[0]) && text.length < 5_000_000);
    const info = await restoreBackup(text);
    const v1 = await db.get("files", "v1");
    check("restoring keeps the big file already on this device", info.files === 1 && v1?.blob?.size === big.size);
    await db.clear("files");
    await restoreBackup(text);
    const v2 = await db.get("files", "v1");
    check("on a fresh device the big file's details come back without the file", v2 && !v2.blob && v2.title === "Long lecture");
  },
  async olderFormats(check) {
    await seed();
    await db.put("files", { id: "f9", title: "x", kind: "link", url: "https://a.b/", stored: false });
    const v3 = JSON.parse(JSON.stringify(await buildBackup()));
    v3.version = 3;
    delete v3.files; delete v3.snippets; delete v3.filesLeftOut;
    const info = await restoreBackup(JSON.stringify(v3));
    check("a version 3 backup (before materials) restores", info.files === 0 && info.snippets === 0 && info.pages === 2);
  },
};

suites["Sync with materials and code"] = {
  async newStores(check) {
    const local = snap({ stores: { files: [{ id: "f1", title: "mine", _mt: 300 }], snippets: [{ id: "s1", code: "a", _mt: 100 }] } });
    const remote = snap({ stores: { files: [{ id: "f1", title: "old", _mt: 100 }, { id: "f2", title: "from web", _mt: 200 }], snippets: [{ id: "s1", code: "b", _mt: 400 }] } });
    const r = mergeSnapshots(local, remote, { lastSync: 50, now: 1000, newId: ids });
    const files = Object.fromEntries(r.merged.stores.files.map((x) => [x.id, x.title]));
    check("files merge newest first", files.f1 === "mine" && files.f2 === "from web");
    check("snippets merge newest first", r.merged.stores.snippets[0].code === "b" && r.local.put.snippets.some((x) => x.id === "s1"));
  },
  async unknownStoresKept(check) {
    const local = snap({ stores: { notes: [] } });
    const remote = snap({ stores: { notes: [], futureThing: [{ id: "z", _mt: 5 }] }, tombs: { futureThing: { y: 9 } } });
    const r = mergeSnapshots(local, remote, { lastSync: 1, now: 10, newId: ids });
    check("a store from a newer app version is passed through, not dropped", r.merged.stores.futureThing?.[0]?.id === "z" && r.merged.tombs.futureThing?.y === 9);
  },
  async clientIdStaysLocal(check) {
    check("the web client ID is a per-device setting", LOCAL_SETTINGS.includes("driveWebClientId"));
  },
};

// ---------- helpers for materials, search and the code runner ----------
import * as M from "../../src/materials.js";
import { searchEntries } from "../../src/search.js";
import { jsRunCore } from "../../src/runner.js";
suites["Materials helpers"] = {
  async youtube(check) {
    check("watch links", M.youtubeId("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42") === "dQw4w9WgXcQ");
    check("short links", M.youtubeId("https://youtu.be/dQw4w9WgXcQ?t=1m5s") === "dQw4w9WgXcQ" && M.youtubeStart("https://youtu.be/dQw4w9WgXcQ?t=1m5s") === 65);
    check("shorts and embeds", M.youtubeId("https://youtube.com/shorts/dQw4w9WgXcQ") === "dQw4w9WgXcQ" && M.youtubeId("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ") === "dQw4w9WgXcQ");
    check("not YouTube", M.youtubeId("https://example.com/watch?v=dQw4w9WgXcQ") === "" && M.youtubeId("nonsense") === "");
  },
  async links(check) {
    check("adds https", M.cleanUrl("arxiv.org/abs/1706.03762") === "https://arxiv.org/abs/1706.03762");
    check("refuses non-web links", M.cleanUrl("javascript:alert(1)") === "" && M.cleanUrl("file:///etc/passwd") === "" && M.cleanUrl("hello") === "");
    check("kinds from links", M.kindForUrl("https://youtu.be/dQw4w9WgXcQ") === "youtube" && M.kindForUrl("https://a.org/paper.PDF") === "pdf" && M.kindForUrl("https://a.org/x") === "link");
    check("kinds from files", M.kindForFile("lec.mp4", "") === "video" && M.kindForFile("a.py", "text/x-python") === "code" && M.kindForFile("deck.pptx", "") === "doc" && M.kindForFile("x.png", "image/png") === "image");
    check("titles from file names", M.titleFromName("week_3-attention.notes.pdf") === "Week 3 attention.notes");
  },
  async times(check) {
    check("formats times", M.fmtTime(754) === "12:34" && M.fmtTime(3723) === "1:02:03" && M.fmtTime(5) === "0:05");
    check("reads times", M.parseTime("12:34") === 754 && M.parseTime("1:02:03") === 3723 && M.parseTime("95") === 95 && M.parseTime("abc") === null);
    const marks = M.addMark(M.addMark([{ t: 90, text: "b" }], 30.4, "a"), 90, "b2");
    check("bookmarks sorted, one per second", marks.length === 2 && marks[0].t === 30 && marks[1].text === "b2");
    check("code language from file", M.codeLang("x.py") === "python" && M.codeLang("x.mjs") === "js" && M.codeLang("x.txt") === "");
  },
};
suites["Search"] = {
  async ranking(check) {
    const entries = [
      { type: "Note", title: "Gradient descent notes", text: "learning rate and momentum", href: "#/note/1" },
      { type: "Lesson", title: "Optimisers", text: "Adam builds on gradient descent with momentum", href: "#/lesson/a/b" },
      { type: "Code", title: "Softmax", text: "import numpy as np", href: "#/code/1" },
    ];
    const hits = searchEntries(entries, "gradient momentum");
    check("every word must match", hits.length === 2);
    check("title matches rank first", hits[0].href === "#/note/1");
    check("results carry a snippet", typeof hits[1].snippet === "string" && /momentum/i.test(hits[1].snippet));
    check("accents and case don't matter", searchEntries([{ title: "Café", text: "" }], "CAFE").length === 1);
    check("empty query finds nothing", searchEntries(entries, "  ").length === 0);
  },
};
suites["Code lab JavaScript runner"] = {
  async runs(check) {
    const out = [];
    const ok = await jsRunCore({ code: 'console.log("hi", 1 + 2); const n = input("n? "); console.log(Number(n) * 2); await Promise.resolve(); console.log({ a: 1 })', stdin: "21\n" }, (m) => out.push(m));
    const text = out.filter((m) => m.type === "out").map((m) => m.text).join("");
    check("prints, reads input and awaits", ok === true && text.includes("hi 3") && text.includes("42") && text.includes('"a": 1'));
    const err = [];
    const bad = await jsRunCore({ code: "let a = 1;\nnope();", stdin: "" }, (m) => err.push(m));
    const etext = err.filter((m) => m.type === "err").map((m) => m.text).join("");
    check("errors name the line", bad === false && /ReferenceError/.test(etext) && /line 2/.test(etext));
  },
};
