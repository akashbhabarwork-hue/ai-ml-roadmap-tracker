// Minimal IndexedDB wrapper. Stores: kv (out-of-line keys), notes, projects, recordings, plans, pages (keyPath "id").
// Version 2 added "plans", version 3 "pages" (handwritten notes), version 4 "files" (your own videos, documents
// and links) and "snippets" (Code lab). Upgrades only create missing stores, so existing data is kept.
//
// Change tracking for Google Drive sync:
// - every put into a synced store stamps the item with _mt (ms since epoch) unless the write came from sync;
// - every remove from a synced store leaves a tombstone in kv "_tombs" so the delete reaches other devices;
// - writes to kv "settings" and "progress" record per-key change times in kv "_kvtimes".
const DB_NAME = "roadmap-tracker";
const DB_VERSION = 4;
const STORES = ["kv", "notes", "projects", "recordings", "plans", "pages", "files", "snippets"];
export const SYNC_STORES = ["notes", "projects", "recordings", "plans", "pages", "files", "snippets"];
export const SYNC_KV = ["settings", "progress"];

let dbPromise;
const listeners = new Set();
export const onChange = (fn) => listeners.add(fn);
const emit = (store) => listeners.forEach((fn) => { try { fn(store); } catch { /* listener errors never block a save */ } });

function openDb() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        for (const name of STORES) {
          if (!db.objectStoreNames.contains(name)) {
            db.createObjectStore(name, name === "kv" ? undefined : { keyPath: "id" });
          }
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  return dbPromise;
}

async function run(store, mode, fn) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(store, mode);
    const request = fn(tx.objectStore(store));
    tx.oncomplete = () => resolve(request ? request.result : undefined);
    tx.onerror = () => reject(tx.error);
    tx.onabort = () => reject(tx.error);
  });
}

const rawPut = (store, value, key) => run(store, "readwrite", (s) => (key === undefined ? s.put(value) : s.put(value, key)));
const rawGet = (store, key) => run(store, "readonly", (s) => s.get(key));

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// opts.sync: the write came from sync or a restore, so keep the item's own _mt and don't announce a change.
// opts.mt: stamp this time instead of now (used for built-in defaults so they never beat real edits).
export async function put(store, value, key, opts = {}) {
  if (SYNC_STORES.includes(store) && value && !opts.sync) value._mt = opts.mt ?? Date.now();
  if (store === "kv" && SYNC_KV.includes(key) && !opts.sync) {
    const old = (await rawGet("kv", key)) || {};
    const times = (await rawGet("kv", "_kvtimes")) || {};
    const t = (times[key] ||= {});
    const now = opts.mt ?? Date.now();
    let changed = false;
    for (const k of new Set([...Object.keys(old), ...Object.keys(value || {})])) {
      if (!same(old[k], value?.[k])) { t[k] = now; changed = true; }
    }
    if (changed) await rawPut("kv", times, "_kvtimes");
  }
  const res = await rawPut(store, value, key);
  if (!opts.sync && (SYNC_STORES.includes(store) || (store === "kv" && SYNC_KV.includes(key)))) emit(store);
  return res;
}

export async function remove(store, key, opts = {}) {
  if (SYNC_STORES.includes(store) && !opts.sync) {
    const tombs = (await rawGet("kv", "_tombs")) || {};
    (tombs[store] ||= {})[key] = Date.now();
    await rawPut("kv", tombs, "_tombs");
  }
  const res = await run(store, "readwrite", (s) => s.delete(key));
  if (SYNC_STORES.includes(store) && !opts.sync) emit(store);
  return res;
}

export const get = rawGet;
export const getAll = (store) => run(store, "readonly", (s) => s.getAll());
export const clear = (store) => run(store, "readwrite", (s) => s.clear());
export const storeNames = STORES;
