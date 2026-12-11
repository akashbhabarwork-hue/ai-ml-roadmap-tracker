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
