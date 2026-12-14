// Backup / restore of all app data as one JSON file.
// On Android the file is written to the cache dir and handed to the share sheet,
// where "Drive" saves it to Google Drive. Restore reads a file picked from Drive.
import { Capacitor } from "@capacitor/core";
import { Filesystem, Directory, Encoding } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";
import * as db from "./db.js";

const BACKUP_APP_ID = "roadmap-tracker";
const BACKUP_FORMAT_VERSION = 4; // 2 added learning plans, 3 handwritten notes (pages), 4 your own files and Code lab snippets. Older files still restore.
// Files you attach go in as base64 up to this size. Bigger ones keep only their details, so the backup stays a size
// a phone can open; Google Drive sync carries the file itself.
export const BACKUP_FILE_LIMIT = 20 * 1024 * 1024;
const WRITE_CHUNK_CHARS = 512 * 1024;

export function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

export function base64ToBlob(b64, mime) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Blob([bytes], { type: mime || "application/octet-stream" });
}

export async function buildBackup() {
  const recordings = await db.getAll("recordings");
  const packed = [];
  for (const r of recordings) {
    const { blob, ...meta } = r;
    packed.push({ ...meta, data: blob ? await blobToBase64(blob) : "" });
  }
  // Handwritten pages: the image goes in as base64. The thumbnail is left out; the app remakes it.
  const pages = [];
  for (const p of await db.getAll("pages")) {
    const { blob, thumb, ...meta } = p;
    if (blob) pages.push({ ...meta, data: await blobToBase64(blob) });
  }
  const files = [];
  let filesLeftOut = 0;
  for (const f of await db.getAll("files")) {
    const { blob, ...meta } = f;
    if (blob && blob.size <= BACKUP_FILE_LIMIT) files.push({ ...meta, data: await blobToBase64(blob) });
    else { if (blob) filesLeftOut++; files.push(meta); }
  }
  return {
    app: BACKUP_APP_ID,
    version: BACKUP_FORMAT_VERSION,
    exportedAt: new Date().toISOString(),
    settings: (await db.get("kv", "settings")) || {},
    progress: (await db.get("kv", "progress")) || {},
    notes: await db.getAll("notes"),
    projects: await db.getAll("projects"),
    recordings: packed,
    plans: await db.getAll("plans"),
    pages,
    files,
    filesLeftOut,
    snippets: await db.getAll("snippets"),
  };
}

function backupFileName() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `roadmap-tracker-backup-${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}-${pad(d.getHours())}${pad(d.getMinutes())}.json`;
}

async function writeLargeText(path, text) {
  const first = text.slice(0, WRITE_CHUNK_CHARS);
  const res = await Filesystem.writeFile({ path, data: first, directory: Directory.Cache, encoding: Encoding.UTF8 });
  for (let i = WRITE_CHUNK_CHARS; i < text.length; i += WRITE_CHUNK_CHARS) {
    await Filesystem.appendFile({
      path,
      data: text.slice(i, i + WRITE_CHUNK_CHARS),
      directory: Directory.Cache,
      encoding: Encoding.UTF8,
    });
  }
  return res.uri;
}

export async function shareFile(name, text, title) {
  if (Capacitor.isNativePlatform()) {
    const uri = await writeLargeText(name, text);
    await Share.share({ title, text: title, files: [uri], dialogTitle: "Save to Google Drive" });
  } else {
    const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
}

export async function shareBlob(name, blob, title) {
  if (Capacitor.isNativePlatform()) {
    const b64 = await blobToBase64(blob);
    const res = await Filesystem.writeFile({ path: name, data: b64, directory: Directory.Cache });
    await Share.share({ title, files: [res.uri], dialogTitle: title });
  } else {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
}

export async function exportBackup() {
  const data = await buildBackup();
  const text = JSON.stringify(data);
  await shareFile(backupFileName(), text, "Roadmap Tracker backup");
  return { bytes: text.length, recordings: data.recordings.length, notes: data.notes.length, plans: data.plans.length, pages: data.pages.length,
    files: data.files.length, filesLeftOut: data.filesLeftOut, snippets: data.snippets.length };
}

export async function restoreBackup(text) {
  const data = JSON.parse(text);
  if (data.app !== BACKUP_APP_ID) throw new Error("This file is not a Roadmap Tracker backup.");
  if (Number(data.version) > BACKUP_FORMAT_VERSION) throw new Error("This backup was made by a newer version of the app. Update the app first.");
  // Check every page image decodes before anything on the phone is cleared.
  const pages = [];
  for (const p of Array.isArray(data.pages) ? data.pages : []) {
    if (!p || !p.id || !p.data) continue;
    const { data: b64, thumb, ...meta } = p;
    pages.push({ ...meta, blob: base64ToBlob(b64, meta.mime || "image/jpeg") });
  }
  const files = [];
  for (const f of Array.isArray(data.files) ? data.files : []) {
    if (!f || !f.id) continue;
    const { data: b64, ...meta } = f;
    files.push({ ...meta, blob: b64 ? base64ToBlob(b64, meta.mime) : null });
  }
  // A file too big for the backup keeps its details. If this device already has it, the file stays.
  const keepBlobs = new Map();
  for (const f of files) if (!f.blob && f.stored) { const old = await db.get("files", f.id); if (old?.blob) keepBlobs.set(f.id, old.blob); }
  // API keys live in the secure key store, not in IndexedDB, so a restore never touches them.
  // The Google Drive connection (kv "sync") is kept too: it belongs to this phone, not to the backup.
  const syncState = await db.get("kv", "sync");
  for (const s of db.storeNames) await db.clear(s);
  if (syncState) await db.put("kv", syncState, "sync", { sync: true });
  await db.put("kv", data.settings || {}, "settings");
  await db.put("kv", data.progress || {}, "progress");
  for (const n of data.notes || []) await db.put("notes", n);
  for (const p of data.projects || []) await db.put("projects", p);
  for (const r of data.recordings || []) {
    const { data: b64, ...meta } = r;
    await db.put("recordings", { ...meta, blob: b64 ? base64ToBlob(b64, meta.mime) : null });
  }
  for (const p of data.plans || []) if (p && p.id) await db.put("plans", p);
  for (const p of pages) await db.put("pages", p);
  for (const f of files) await db.put("files", { ...f, blob: f.blob || keepBlobs.get(f.id) || null });
  for (const s of Array.isArray(data.snippets) ? data.snippets : []) if (s && s.id) await db.put("snippets", s);
  return { notes: (data.notes || []).length, recordings: (data.recordings || []).length, plans: (data.plans || []).length, pages: pages.length,
    files: files.length, snippets: (data.snippets || []).length };
}
