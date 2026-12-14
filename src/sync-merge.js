// Merges this phone's data with the copy in Google Drive. Pure functions, so they can be tested without a phone.
//
// A snapshot is { settings: {values, times}, progress: {values, times}, stores: {notes: [...], ...}, tombs: {notes: {id: time}} }.
// Items carry _mt (when they last changed). Large files (page images, recordings) are not in a snapshot;
// drive.js moves them separately.
//
// Rules:
// - Items: the newest change wins, item by item. A delete wins only if it happened after the last change to the item.
// - Notes edited on both sides since the last sync: the newest edit wins and the other edit is kept as a
//   "conflict copy" note, so no writing is lost.
// - Settings and progress: the newest change wins, key by key. Daily activity and study minutes are combined.
// - On the very first sync of a phone, where both sides have a value for the same setting, Drive's value wins,
//   so a newly set-up phone doesn't overwrite the start date and name you already use.
export const SYNC_STORES = ["notes", "projects", "recordings", "plans", "pages", "files", "snippets"];
// Settings that belong to one phone: reminders are scheduled on the phone, AI keys stay on the phone.
export const LOCAL_SETTINGS = ["reminder", "lastBackup", "aiProvider", "aiBaseUrl", "aiModels", "seeded", "driveWebClientId"];
const TOMB_DAYS = 120;

// JSON with object keys in a fixed order, so the same data always compares equal.
export function stableJson(v) {
  if (Array.isArray(v)) return `[${v.map(stableJson).join(",")}]`;
  if (v && typeof v === "object") return `{${Object.keys(v).sort().filter((k) => v[k] !== undefined).map((k) => `${JSON.stringify(k)}:${stableJson(v[k])}`).join(",")}}`;
  return JSON.stringify(v) ?? "null";
}
const sameJson = (a, b) => stableJson(a) === stableJson(b);
const withoutMt = (x) => { if (!x) return x; const { _mt, ...rest } = x; return rest; };

function unionValue(kind, a, b) {
  const out = { ...(a || {}) };
  for (const [k, v] of Object.entries(b || {})) {
    if (kind === "max") out[k] = Math.max(Number(out[k]) || 0, Number(v) || 0);
    else out[k] = out[k] || v;
  }
  return out;
}

export function mergeKv(L, R, { skip = [], union = {}, preferRemote = false } = {}) {
  const lv = L?.values || {};
  const rv = R?.values || {};
  const lt = L?.times || {};
  const rt = R?.times || {};
  const values = {};
  const times = {};
  const keys = new Set([...Object.keys(lv), ...Object.keys(rv), ...Object.keys(lt), ...Object.keys(rt)]);
  for (const k of keys) {
    if (skip.includes(k)) continue;
    const inL = k in lv;
    const inR = k in rv;
    const tl = lt[k] || 0;
    const tr = rt[k] || 0;
    if (union[k] && inL && inR) {
      values[k] = unionValue(union[k], lv[k], rv[k]);
      times[k] = Math.max(tl, tr);
      continue;
    }
    let fromRemote;
    if (preferRemote && inL && inR) fromRemote = true;
    else if (preferRemote && inR && !inL && !tl) fromRemote = true;
    else fromRemote = tr > tl;
    const has = fromRemote ? inR : inL;
    if (has) values[k] = fromRemote ? rv[k] : lv[k];
    times[k] = Math.max(tl, tr);
  }
  return { values, times };
}

// opts: { lastSync, firstSync, now, newId }
export function mergeSnapshots(local, remote, opts = {}) {
  const now = opts.now ?? Date.now();
  const lastSync = opts.lastSync || 0;
  const firstSync = !!opts.firstSync;
  const newId = opts.newId || (() => `${now.toString(36)}${Math.random().toString(36).slice(2, 8)}`);
  const remoteHasData = !!remote && (Object.keys(remote.settings?.values || {}).length > 0 || SYNC_STORES.some((s) => (remote.stores?.[s] || []).length));
  const preferRemote = firstSync && remoteHasData;

  const settings = mergeKv(local.settings, remote?.settings, { skip: LOCAL_SETTINGS, preferRemote });
  const progress = mergeKv(local.progress, remote?.progress, { union: { _activity: "or", _study: "max" }, preferRemote });
  // Settings that stay on this phone are put back for the phone, and left out of what goes to Drive.
  const localSettings = { values: { ...settings.values }, times: { ...settings.times } };
  for (const k of LOCAL_SETTINGS) {
    if (k in (local.settings?.values || {})) localSettings.values[k] = local.settings.values[k];
    if (local.settings?.times?.[k]) localSettings.times[k] = local.settings.times[k];
  }

  const merged = { settings, progress, stores: {}, tombs: {} };
  const put = {};
  const del = {};
  let conflicts = 0;
  const oldest = now - TOMB_DAYS * 864e5;

  for (const store of SYNC_STORES) {
    const lmap = new Map((local.stores?.[store] || []).filter((x) => x && x.id).map((x) => [x.id, x]));
    const rmap = new Map((remote?.stores?.[store] || []).filter((x) => x && x.id).map((x) => [x.id, x]));
    const tl = local.tombs?.[store] || {};
    const tr = remote?.tombs?.[store] || {};
    const ids = new Set([...lmap.keys(), ...rmap.keys(), ...Object.keys(tl), ...Object.keys(tr)]);
    const out = [];
    const tombs = {};
    put[store] = [];
    del[store] = [];
    for (const id of ids) {
      const l = lmap.get(id);
      const r = rmap.get(id);
      const tomb = Math.max(tl[id] || 0, tr[id] || 0);
      let best = l;
      if (r && (!l || (r._mt || 0) > (l._mt || 0))) best = r;
      if (!best || (tomb && tomb >= (best._mt || 0))) {
        if (tomb >= oldest) tombs[id] = tomb;
        if (l) del[store].push(id);
        continue;
      }
      out.push(best);
      if (best !== l && !sameJson(best, l)) put[store].push(best);
      if (store === "notes" && l && r && !firstSync && (l._mt || 0) > lastSync && (r._mt || 0) > lastSync && !sameJson(withoutMt(l), withoutMt(r))) {
        const loser = best === l ? r : l;
        const copy = { ...loser, id: newId(), title: `${loser.title || "Untitled"} (conflict copy)`, updatedAt: new Date(now).toISOString(), _mt: now };
        out.push(copy);
        put[store].push(copy);
        conflicts++;
      }
    }
    merged.stores[store] = out;
    merged.tombs[store] = tombs;
  }
  // Stores that a newer version of the app added stay in Drive untouched, so an older copy of the app can't drop them.
  for (const [k, v] of Object.entries(remote?.stores || {})) if (!SYNC_STORES.includes(k)) merged.stores[k] = v;
  for (const [k, v] of Object.entries(remote?.tombs || {})) if (!SYNC_STORES.includes(k)) merged.tombs[k] = v;
  return {
    merged,
    local: { settings: localSettings, progress, put, del, tombs: merged.tombs },
    conflicts,
    changedRemote: !remote || !sameJson(stripVolatile(remote), stripVolatile(merged)),
  };
}

const sortById = (arr) => [...(arr || [])].sort((a, b) => String(a.id).localeCompare(String(b.id)));
function stripVolatile(s) {
  return {
    settings: s.settings, progress: s.progress,
    tombs: Object.fromEntries(SYNC_STORES.map((k) => [k, s.tombs?.[k] || {}])),
    stores: Object.fromEntries(SYNC_STORES.map((k) => [k, sortById(s.stores?.[k])])),
  };
}
