import * as db from "./mock-db.js";
import { buildBackup, restoreBackup } from "../../src/backup.js";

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
      check("backup is format 3", data.version === 3);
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
      try { await restoreBackup(JSON.stringify({ app: "roadmap-tracker", version: 4 })); } catch (e) { msg = e.message; }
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
