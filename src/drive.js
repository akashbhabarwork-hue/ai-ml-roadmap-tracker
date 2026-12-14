// Google Drive sync: keeps the app's data in a "Roadmap Tracker" folder in the user's Google Drive
// and merges it with this device's data. On Android sign-in is native (GoogleDrivePlugin.java); in the web
// version it uses Google Identity Services (gauth-web.js). Both ask only for the drive.file scope, so the
// app sees just the files it created.
//
// Folder contents:
//   roadmap-data.json              settings, progress, notes, projects, plans, page and recording details
//   page-<id>.jpg                  one file per handwritten page
//   recording-<id>.<ext>           one file per recording
//   file-<id>.<ext>                one file per video or document you attached (links have no file)
import { Capacitor, registerPlugin } from "@capacitor/core";
import * as db from "./db.js";
import { webToken, revokeWebToken, forgetWebToken, loadGis } from "./gauth-web.js";
import { mergeSnapshots, SYNC_STORES } from "./sync-merge.js";

const GoogleDrive = registerPlugin("GoogleDrive");
const API = "https://www.googleapis.com/drive/v3";
const UPLOAD = "https://www.googleapis.com/upload/drive/v3";
const FOLDER_NAME = "Roadmap Tracker";
const DATA_NAME = "roadmap-data.json";
const DATA_FORMAT = 1;
const BLOB_STORES = { pages: "page", recordings: "recording", files: "file" };
const SIMPLE_UPLOAD_LIMIT = 4.5 * 1024 * 1024;
/** Attached files bigger than this stay on the device where they were added. */
export const DRIVE_FILE_LIMIT = 200 * 1024 * 1024;
const PHASE_NAMES = { page: "handwritten pages", recording: "recordings", file: "your files" };

const isWeb = () => !Capacitor.isNativePlatform();
export const driveAvailable = () => isWeb() || Capacitor.getPlatform() === "android";
export const driveIsWeb = isWeb;
/** The Google OAuth client ID for the web version: from config.js (set when the site is built) or from Settings. */
export async function webClientId() {
  const fromSettings = ((await db.get("kv", "settings")) || {}).driveWebClientId;
  return String(fromSettings || globalThis.RT_CONFIG?.googleWebClientId || "").trim();
}
export const preloadWebSignIn = () => { if (isWeb()) loadGis().catch(() => {}); };
// Links have no file to move; very big files stay on the device that has them.
const hasDriveBlob = (store, item) => store !== "files" || (!!item.stored && !item.localOnly);

// ----- status shared with the UI -----
const status = { running: false, phase: "", error: null, errorCode: null };
const listeners = new Set();
export const onSyncStatus = (fn) => listeners.add(fn);
const announce = () => listeners.forEach((fn) => { try { fn({ ...status }); } catch {} });
export const syncStatus = () => ({ ...status });
export async function syncState() { return (await db.get("kv", "sync")) || {}; }
async function saveSyncState(patch) {
  const s = { ...(await syncState()), ...patch };
  await db.put("kv", s, "sync", { sync: true });
  return s;
}

// ----- access token (memory only) -----
let token = null;
let tokenAt = 0;
async function getToken(interactive = false) {
  if (token && Date.now() - tokenAt < 40 * 60e3) return token;
  if (isWeb()) {
    const st = await syncState();
    token = await webToken(await webClientId(), { interactive, hint: st.email || "" });
    tokenAt = Date.now();
    return token;
  }
  const r = await GoogleDrive.authorize({ interactive });
  token = r.accessToken;
  tokenAt = Date.now();
  return token;
}

class DriveError extends Error {
  constructor(message, status, code) { super(message); this.status = status; this.code = code; }
}
async function call(url, opts = {}, retried = false) {
  const t = await getToken(false);
  let res;
  try {
    res = await fetch(url.startsWith("http") ? url : API + url, { ...opts, headers: { Authorization: `Bearer ${t}`, ...(opts.headers || {}) } });
  } catch {
    throw new DriveError("No connection to Google Drive.", 0, "NETWORK");
  }
  if (res.status === 401 && !retried) { token = null; if (isWeb()) forgetWebToken(); return call(url, opts, true); }
  if (!res.ok) {
    let msg = `Google Drive answered ${res.status}.`;
    try { const j = await res.json(); if (j?.error?.message) msg = j.error.message; } catch {}
    if (res.status === 403 && /has not been used|is disabled|accessNotConfigured/i.test(msg)) throw new DriveError("The Google Drive API isn't turned on for this app's Google Cloud project.", 403, "SETUP_NEEDED");
    throw new DriveError(msg, res.status, res.status === 429 || res.status >= 500 ? "TRY_LATER" : "API");
  }
  return res;
}
const getJson = async (url, opts) => (await call(url, opts)).json();
const q = (s) => encodeURIComponent(s);

function multipart(meta, media, mime) {
  const b = `rt${Math.random().toString(36).slice(2)}`;
  const body = new Blob([
    `--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n--${b}\r\nContent-Type: ${mime}\r\n\r\n`,
    media,
    `\r\n--${b}--`,
  ]);
  return { body, headers: { "Content-Type": `multipart/related; boundary=${b}` } };
}
// Creates or replaces a file. Large files use a resumable upload.
async function upload({ fileId, name, parent, mime, media, appProperties }) {
  const meta = fileId ? { appProperties } : { name, parents: [parent], mimeType: mime, appProperties };
  const method = fileId ? "PATCH" : "POST";
  const path = fileId ? `/files/${fileId}` : "/files";
  if ((media.size || 0) <= SIMPLE_UPLOAD_LIMIT) {
    const { body, headers } = multipart(meta, media, mime);
    return getJson(`${UPLOAD}${path}?uploadType=multipart&fields=id`, { method, body, headers });
  }
  const start = await call(`${UPLOAD}${path}?uploadType=resumable&fields=id`, {
    method, body: JSON.stringify(meta), headers: { "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": mime },
  });
  const at = start.headers.get("Location");
  if (!at) throw new DriveError("Google Drive didn't accept a large file upload.", 0, "API");
  return getJson(at, { method: "PUT", body: media, headers: { "Content-Type": mime } });
}

async function ensureFolder(st) {
  if (st.folderId) {
    try {
      const f = await getJson(`/files/${st.folderId}?fields=id,trashed`);
      if (!f.trashed) return st.folderId;
    } catch (e) { if (e.status !== 404) throw e; }
  }
  const found = await getJson(`/files?q=${q(`mimeType='application/vnd.google-apps.folder' and name='${FOLDER_NAME}' and trashed=false and 'root' in parents`)}&orderBy=createdTime&fields=files(id)&spaces=drive`);
  if (found.files?.length) return found.files[0].id;
  const made = await getJson("/files?fields=id", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: FOLDER_NAME, mimeType: "application/vnd.google-apps.folder", appProperties: { rt: "folder" } }),
  });
  return made.id;
}
async function listFolder(folderId) {
  const files = [];
  let page = "";
  do {
    const r = await getJson(`/files?q=${q(`'${folderId}' in parents and trashed=false`)}&pageSize=1000&fields=nextPageToken,files(id,name,appProperties,modifiedTime)&spaces=drive${page ? `&pageToken=${q(page)}` : ""}`);
    files.push(...(r.files || []));
    page = r.nextPageToken || "";
  } while (page);
  return files;
}

// ----- local snapshot -----
const strip = (item) => { const { blob, thumb, ...meta } = item; return meta; };
async function localSnapshot() {
  const times = (await db.get("kv", "_kvtimes")) || {};
  const snap = {
    settings: { values: (await db.get("kv", "settings")) || {}, times: times.settings || {} },
    progress: { values: (await db.get("kv", "progress")) || {}, times: times.progress || {} },
    stores: {},
    tombs: (await db.get("kv", "_tombs")) || {},
  };
  const full = {};
  for (const s of SYNC_STORES) {
    full[s] = new Map((await db.getAll(s)).map((x) => [x.id, x]));
    snap.stores[s] = [...full[s].values()].map(strip);
  }
  return { snap, full, kvStamp: JSON.stringify([times, snap.tombs]) };
}
const blobRev = (item) => String(item.blobRev || item.id);
const extFor = (item, store) => {
  const mime = item.mime || "";
  if (store === "pages") return "jpg";
  if (store === "files") return (String(item.name || "").match(/\.([A-Za-z0-9]{1,8})$/)?.[1] || "bin").toLowerCase();
  return /mp4|aac|m4a/.test(mime) ? "m4a" : /ogg/.test(mime) ? "ogg" : "webm";
};

// ----- one sync -----
let running = null;
let again = false;
export function syncNow(reason = "manual") {
  if (running) { again = true; return running; }
  running = (async () => {
    let result;
    try {
      do { again = false; result = await syncOnce(reason); } while (again);
    } finally { running = null; }
    return result;
  })();
  return running;
}

async function syncOnce() {
  const st = await syncState();
  if (!st.connected) return { skipped: true };
  status.running = true; status.error = null; status.errorCode = null; status.phase = "Syncing…"; announce();
  try {
    const folderId = await ensureFolder(st);
    const files = await listFolder(folderId);
    const dataFile = files.find((f) => f.appProperties?.rt === "data") || files.find((f) => f.name === DATA_NAME);
    let remote = null;
    if (dataFile) {
      remote = await (await call(`/files/${dataFile.id}?alt=media`)).json();
      if (remote?.format > DATA_FORMAT) throw new DriveError("Your Drive data was saved by a newer version of the app. Update the app on this phone.", 0, "UPDATE_APP");
    }
    const { snap, full, kvStamp } = await localSnapshot();
    const firstSync = !st.lastSync;
    const m = mergeSnapshots(snap, remote, { lastSync: st.lastSync || 0, firstSync });

    // Large files: upload what's newer here, download what's newer in Drive, remove what was deleted.
    const blobFiles = new Map(files.filter((f) => f.appProperties?.rt === "blob").map((f) => [`${f.appProperties.store}:${f.appProperties.itemId}`, f]));
    const downloaded = new Map();
    const waiting = new Set();
    let uploads = 0;
    for (const [store, prefix] of Object.entries(BLOB_STORES)) {
      const live = new Set();
      for (const item of m.merged.stores[store]) {
        if (!hasDriveBlob(store, item)) continue;
        live.add(item.id);
        const rev = blobRev(item);
        const mine = full[store].get(item.id);
        const file = blobFiles.get(`${store}:${item.id}`);
        if (mine?.blob && blobRev(mine) === rev) {
          if (!file || file.appProperties.rev !== rev) {
            if (mine.blob.size > DRIVE_FILE_LIMIT) continue;
            status.phase = `Uploading ${PHASE_NAMES[prefix]}…`; announce();
            await upload({ fileId: file?.id, name: `${prefix}-${item.id}.${extFor(item, store)}`, parent: folderId, mime: item.mime || mine.blob.type || "application/octet-stream",
              media: mine.blob, appProperties: { rt: "blob", store, itemId: item.id, rev } });
            uploads++;
          }
        } else if (file && file.appProperties.rev === rev) {
          status.phase = `Downloading ${PHASE_NAMES[prefix]}…`; announce();
          const blob = await (await call(`/files/${file.id}?alt=media`)).blob();
          downloaded.set(`${store}:${item.id}`, blob.type ? blob : new Blob([blob], { type: item.mime || "" }));
        } else {
          waiting.add(`${store}:${item.id}`); // the other phone hasn't finished uploading this file yet
        }
      }
      for (const [key, f] of blobFiles) {
        if (key.startsWith(`${store}:`) && !live.has(f.appProperties.itemId)) await call(`/files/${f.id}`, { method: "DELETE" }).catch(() => {});
      }
    }

    if (m.changedRemote || !dataFile) {
      status.phase = "Saving to Drive…"; announce();
      const body = { app: "roadmap-tracker", format: DATA_FORMAT, savedAt: new Date().toISOString(), ...m.merged };
      await upload({ fileId: dataFile?.id, name: DATA_NAME, parent: folderId, mime: "application/json", media: new Blob([JSON.stringify(body)], { type: "application/json" }), appProperties: { rt: "data" } });
    }

    // Apply to this phone, skipping anything edited on the phone while the sync ran.
    let applied = 0;
    for (const store of SYNC_STORES) {
      for (const item of m.local.put[store]) {
        const now = await db.get(store, item.id);
        const before = full[store].get(item.id);
        if (now && (now._mt || 0) !== (before?._mt || 0)) { again = true; continue; }
        let value = { ...item };
        if (BLOB_STORES[store] && !hasDriveBlob(store, item)) {
          value.blob = now?.blob || null; // a link, or a big file that only one device keeps
        } else if (BLOB_STORES[store]) {
          const key = `${store}:${item.id}`;
          if (downloaded.has(key)) value.blob = downloaded.get(key);
          else if (now?.blob && blobRev(now) === blobRev(item)) { value.blob = now.blob; value.thumb = now.thumb; }
          else if (waiting.has(key)) continue;
          else continue;
        }
        await db.put(store, value, undefined, { sync: true });
        downloaded.delete(`${store}:${item.id}`);
        applied++;
      }
      for (const id of m.local.del[store]) {
        const now = await db.get(store, id);
        const before = full[store].get(id);
        if (now && (now._mt || 0) !== (before?._mt || 0)) { again = true; continue; }
        await db.remove(store, id, { sync: true });
        applied++;
      }
    }
    // A file that is newest on this device but whose content only Drive has (after a restore of a big file, say).
    for (const [key, blob] of downloaded) {
      const [store, id] = [key.slice(0, key.indexOf(":")), key.slice(key.indexOf(":") + 1)];
      const now = await db.get(store, id);
      if (now && !now.blob) { await db.put(store, { ...now, blob }, undefined, { sync: true }); applied++; }
    }
    const times = (await db.get("kv", "_kvtimes")) || {};
    const tombs = (await db.get("kv", "_tombs")) || {};
    if (JSON.stringify([times, tombs]) === kvStamp) {
      await db.put("kv", m.local.settings.values, "settings", { sync: true });
      await db.put("kv", m.local.progress.values, "progress", { sync: true });
      await db.put("kv", { ...times, settings: m.local.settings.times, progress: m.local.progress.times }, "_kvtimes", { sync: true });
      await db.put("kv", m.local.tombs, "_tombs", { sync: true });
    } else {
      again = true; // settings or progress changed while syncing; go round once more
    }
    await saveSyncState({ folderId, lastSync: Date.now(), lastError: null, waiting: waiting.size });
    status.phase = "";
    return { applied, uploads, conflicts: m.conflicts, waiting: waiting.size, firstSync };
  } catch (e) {
    const code = e.code || e.message?.match(/^[A-Z_]+$/)?.[0] || "ERROR";
    status.error = friendly(e);
    status.errorCode = code;
    await saveSyncState({ lastError: status.error, lastErrorCode: code, lastErrorAt: Date.now() });
    throw e;
  } finally {
    status.running = false;
    announce();
  }
}
function friendly(e) {
  if (e.code === "NEEDS_SIGN_IN") return "Google needs you to sign in again. Tap Sync now.";
  if (e.code === "NETWORK") return "No connection to Google Drive. It will try again later.";
  if (e.code === "TRY_LATER") return "Google Drive is busy. It will try again later.";
  return e.message || "Sync didn't finish.";
}

// ----- connect / disconnect -----
let signing = null;
/** { packageName, sha1: [..], debugKey } for the Google Cloud setup help. */
export async function signingInfo() {
  if (isWeb()) return { web: true, origin: location.origin, clientId: await webClientId() };
  if (!signing && driveAvailable()) { try { signing = await GoogleDrive.signingInfo(); } catch { signing = {}; } }
  return signing || {};
}

export async function connectDrive() {
  token = null;
  status.phase = "Waiting for Google sign-in…";
  status.connecting = true;
  announce();
  try {
    await getToken(true);
  } catch (e) {
    // Keep the reason so Settings can explain it instead of looking like nothing happened.
    await saveSyncState({ lastError: e.message || "Google sign-in didn't finish.", lastErrorCode: e.code || "SIGN_IN_FAILED", lastErrorAt: Date.now() });
    throw e;
  } finally {
    status.connecting = false;
    status.phase = "";
    announce();
  }
  let email = "";
  try { email = (await getJson("/about?fields=user(emailAddress)")).user?.emailAddress || ""; } catch {}
  await saveSyncState({ connected: true, email, lastSync: 0, lastError: null, connectedAt: Date.now() });
  return syncNow("connect");
}
export async function disconnectDrive() {
  const t = token;
  token = null;
  const st = await syncState();
  await db.put("kv", { folderId: st.folderId || null }, "sync", { sync: true });
  if (isWeb()) { revokeWebToken(t); return; }
  if (t) { try { await GoogleDrive.revoke({ token: t }); } catch {} }
}
// A sync after "Sync now" may need the account picker or consent screen again.
export async function syncInteractive() {
  token = null;
  if (isWeb()) forgetWebToken();
  await getToken(true);
  return syncNow("manual");
}
