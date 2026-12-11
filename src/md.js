// Markdown for text that comes from an AI or a pasted plan. Raw HTML is shown as text, links are
// limited to http(s) and mailto, and images become plain links, so pasted content can't run code
// or load anything by itself.
import { Marked } from "marked";

const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function okHref(href) {
  try {
    const u = new URL(href);
    return ["http:", "https:", "mailto:"].includes(u.protocol) ? u.href : "";
  } catch { return ""; }
}

const safe = new Marked({ gfm: true, breaks: true });
safe.use({
  renderer: {
    html({ text }) { return escapeHtml(text); },
    link({ href, tokens }) {
      const label = this.parser.parseInline(tokens);
      const url = okHref(href);
      return url ? `<a href="${escapeHtml(url)}" data-ext="1" rel="noopener noreferrer">${label}</a>` : label;
    },
    image({ href, text }) {
      const url = okHref(href);
      return url ? `<a href="${escapeHtml(url)}" data-ext="1" rel="noopener noreferrer">${escapeHtml(text || "Image")}</a>` : escapeHtml(text || "");
    },
  },
});

export const safeMd = (s) => safe.parse(String(s || ""));
export const safeMdInline = (s) => safe.parseInline(String(s || ""));
