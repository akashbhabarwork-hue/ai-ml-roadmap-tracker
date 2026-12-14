// Search across everything in the app: roadmap days, plan lessons, notes, your files, Code lab snippets
// and handwritten page titles. Pure, so it can be tested without a browser.
//
// An entry: { type, title, text, href, sub }
// Every word of the query has to appear (in the title or the text). Title hits rank first,
// then whole-word hits, then earlier hits.

export const norm = (s) => String(s || "").toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/[`*_#>[\]()]/g, " ");

export function searchEntries(entries, query, limit = 60) {
  const words = norm(query).split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const out = [];
  for (const e of entries) {
    const title = norm(e.title);
    const text = norm(e.text);
    let score = 0;
    let ok = true;
    for (const w of words) {
      const ti = title.indexOf(w);
      const xi = text.indexOf(w);
      if (ti < 0 && xi < 0) { ok = false; break; }
      if (ti >= 0) score += 10 + (ti === 0 ? 3 : 0);
      else score += 2 + Math.max(0, 1 - xi / 2000);
      const hay = ti >= 0 ? title : text;
      const at = ti >= 0 ? ti : xi;
      const before = hay[at - 1];
      const after = hay[at + w.length];
      if ((!before || /\W/.test(before)) && (!after || /\W/.test(after))) score += 2;
    }
    if (ok) out.push({ ...e, score, snippet: snippetFor(e.text, words) });
  }
  return out.sort((a, b) => b.score - a.score || String(a.title).localeCompare(String(b.title))).slice(0, limit);
}

/** About 140 characters of the text around the first hit, so you can see why it matched. */
export function snippetFor(text, words) {
  const raw = String(text || "").replace(/\s+/g, " ").trim();
  if (!raw) return "";
  const low = norm(raw);
  let at = -1;
  for (const w of words) { const i = low.indexOf(w); if (i >= 0 && (at < 0 || i < at)) at = i; }
  if (at < 0) return raw.slice(0, 140);
  const start = Math.max(0, at - 50);
  const end = Math.min(raw.length, start + 140);
  return `${start > 0 ? "…" : ""}${raw.slice(start, end).trim()}${end < raw.length ? "…" : ""}`;
}
