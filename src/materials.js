// Your own learning materials: links, YouTube videos, video files, PDFs, documents, images and code,
// attached to a roadmap day or a lesson. Pure helpers here, so they can be tested without a browser.
//
// A material (IndexedDB store "files"):
//   { id, title, kind, url?, name?, mime?, size?, stored, localOnly?, blob?,
//     linkType: "day" | "lesson" | "", linkId: "3.Mon" | "<planId>:<lessonId>" | "",
//     marks: [{ t, text }], note, createdAt, updatedAt }
// stored: true when the file itself is kept in the app (false for links).
// localOnly: true for a file too big to send to Google Drive; it stays on the device where it was added.

export const KINDS = {
  youtube: { label: "YouTube", icon: "play", cls: "b1" },
  video: { label: "Video", icon: "play", cls: "b1" },
  audio: { label: "Audio", icon: "mic", cls: "b4" },
  pdf: { label: "PDF", icon: "book", cls: "b2" },
  image: { label: "Image", icon: "image", cls: "b4" },
  code: { label: "Code", icon: "bolt", cls: "b3" },
  text: { label: "Text", icon: "note", cls: "b2" },
  doc: { label: "Document", icon: "note", cls: "b2" },
  link: { label: "Link", icon: "arrow", cls: "b3" },
  other: { label: "File", icon: "box", cls: "b5" },
};
export const MAX_FILE_BYTES = 1024 * 1024 * 1024; // 1 GB: past this, phones and browsers struggle to keep a file

const CODE_EXT = ["py", "js", "mjs", "ts", "ipynb", "java", "c", "cpp", "go", "rs", "sql", "r", "sh", "json", "yaml", "yml", "toml"];
const TEXT_EXT = ["md", "markdown", "txt", "csv", "tsv", "log"];
const DOC_EXT = ["doc", "docx", "ppt", "pptx", "xls", "xlsx", "odt", "odp", "ods", "rtf", "epub", "key", "pages", "numbers"];

export const extOf = (name) => (String(name || "").match(/\.([A-Za-z0-9]{1,8})$/)?.[1] || "").toLowerCase();

/** The YouTube video id in a watch, short, embed, shorts or live link, or "". */
export function youtubeId(url) {
  let u;
  try { u = new URL(String(url || "").trim()); } catch { return ""; }
  const host = u.hostname.replace(/^(www|m|music)\./, "");
  const ok = (id) => (/^[\w-]{11}$/.test(id || "") ? id : "");
  if (host === "youtu.be") return ok(u.pathname.slice(1).split("/")[0]);
  if (host === "youtube.com" || host === "youtube-nocookie.com") {
    if (u.pathname === "/watch") return ok(u.searchParams.get("v"));
    const m = u.pathname.match(/^\/(?:embed|shorts|live|v)\/([\w-]{11})/);
    return ok(m?.[1]);
  }
  return "";
}
/** Start time from a YouTube link's t= or start= (e.g. "90", "1m30s"), in seconds. */
export function youtubeStart(url) {
  let u;
  try { u = new URL(String(url || "").trim()); } catch { return 0; }
  const t = u.searchParams.get("t") || u.searchParams.get("start") || "";
  if (/^\d+s?$/.test(t)) return parseInt(t, 10);
  const m = t.match(/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$/);
  return m ? (Number(m[1] || 0) * 3600 + Number(m[2] || 0) * 60 + Number(m[3] || 0)) : 0;
}

/** Adds https:// when it's missing and checks the result is a web address. Returns "" if it isn't one. */
export function cleanUrl(text) {
  let t = String(text || "").trim();
  if (!t) return "";
  if (!/^[a-z][a-z0-9+.-]*:/i.test(t)) t = `https://${t}`;
  try {
    const u = new URL(t);
    if (u.protocol !== "https:" && u.protocol !== "http:") return "";
    if (!u.hostname.includes(".")) return "";
    return u.href;
  } catch { return ""; }
}

/** What kind of material a link is. */
export function kindForUrl(url) {
  if (youtubeId(url)) return "youtube";
  const ext = extOf(new URL(url).pathname);
  if (ext === "pdf") return "pdf";
  if (["mp4", "webm", "mov", "m4v"].includes(ext)) return "video";
  return "link";
}
/** What kind of material a picked file is, from its type and name. */
export function kindForFile(name, mime) {
  const m = String(mime || "").toLowerCase();
  const ext = extOf(name);
  if (m === "application/pdf" || ext === "pdf") return "pdf";
  if (m.startsWith("video/") || ["mp4", "webm", "mov", "m4v", "mkv"].includes(ext)) return "video";
  if (m.startsWith("audio/") || ["mp3", "m4a", "wav", "ogg", "aac", "flac"].includes(ext)) return "audio";
  if (m.startsWith("image/")) return "image";
  if (CODE_EXT.includes(ext)) return "code";
  if (TEXT_EXT.includes(ext) || m.startsWith("text/")) return "text";
  if (DOC_EXT.includes(ext)) return "doc";
  return "other";
}
/** Title from a file name: no extension, separators to spaces. */
export function titleFromName(name) {
  const base = String(name || "").replace(/\.[A-Za-z0-9]{1,8}$/, "").replace(/[_-]+/g, " ").replace(/\s+/g, " ").trim();
  return base ? base.charAt(0).toUpperCase() + base.slice(1) : "Untitled file";
}

/** 754 -> "12:34", 3723 -> "1:02:03". */
export function fmtTime(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${r}` : `${m}:${r}`;
}
/** "12:34" / "1:02:03" / "95" -> seconds, or null when it isn't a time. */
export function parseTime(text) {
  const t = String(text || "").trim();
  if (/^\d+$/.test(t)) return Number(t);
  const m = t.match(/^(?:(\d+):)?(\d{1,2}):(\d{2})$/);
  if (!m) return null;
  return Number(m[1] || 0) * 3600 + Number(m[2]) * 60 + Number(m[3]);
}
/** Bookmarks in time order, one per second. */
export function addMark(marks, t, text) {
  const sec = Math.max(0, Math.round(Number(t) || 0));
  const rest = (marks || []).filter((x) => x.t !== sec);
  return [...rest, { t: sec, text: String(text || "").trim().slice(0, 200) }].sort((a, b) => a.t - b.t);
}

export function fmtSize(bytes) {
  const b = Number(bytes) || 0;
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${Math.round(b / 1024)} KB`;
  if (b < 1024 * 1024 * 1024) return `${(b / 1024 / 1024).toFixed(b < 10 * 1024 * 1024 ? 1 : 0)} MB`;
  return `${(b / 1024 / 1024 / 1024).toFixed(1)} GB`;
}

/** Which Code lab language fits a file, or "". */
export function codeLang(name) {
  const ext = extOf(name);
  if (ext === "py") return "python";
  if (ext === "js" || ext === "mjs") return "js";
  return "";
}
