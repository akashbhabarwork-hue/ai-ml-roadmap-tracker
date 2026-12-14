// Floating "Ask AI" chat. Shown only when an API key is set. On a lesson or topic page the page's
// content goes along as context, so "explain this" means this page. The key is read from the
// phone's secure storage for each request and never stored or logged here. The conversation
// lives in memory only and is cleared by "New chat" or closing the app.
import { chat, AiError } from "./ai.js";
import { safeMd } from "./md.js";

const MAX_TURNS = 20; // older turns are dropped from what is sent, to keep requests small
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

let deps = null; // { ready(), config(), context(), icon(name), toast(msg), hidden() }
let open = false;
let busy = false;
let messages = []; // { role, content, error? }
let fab, panel;

const SYSTEM = `You are a friendly, expert tutor inside a study app for someone preparing for Python and AI/ML engineering interviews.
Answer clearly and correctly. Prefer short answers with a small example; use Markdown, and fenced code blocks for code.
When you write Python, keep configuration in plain module-level variables rather than command-line argument parsers.
If the question is about the page the learner has open, use the page content below. If it isn't, answer it as a general question.
If you aren't sure of something, say so.`;

export function initChat(d) {
  deps = d;
  fab = document.createElement("button");
  fab.className = "chat-fab";
  fab.setAttribute("aria-label", "Ask AI");
  fab.innerHTML = `${deps.icon("sparkle")}<span>Ask AI</span>`;
  fab.addEventListener("click", () => setOpen(true));
  panel = document.createElement("div");
  panel.className = "chat-panel";
  panel.hidden = true;
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Ask AI");
  document.body.append(fab, panel);
  panel.addEventListener("click", onClick);
  panel.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && e.target.matches("textarea")) { e.preventDefault(); send(); }
    if (e.key === "Escape") setOpen(false);
  });
  window.addEventListener("hashchange", () => refreshChat());
  window.addEventListener("popstate", () => { if (open && history.state?.overlay !== "chat") setOpen(false, true); });
  refreshChat();
}

/** Call after every render and when AI settings change. */
export function refreshChat() {
  if (!deps) return;
  const show = deps.ready() && !deps.hidden();
  fab.hidden = !show || open;
  if (!deps.ready() && open) setOpen(false);
  if (open) renderHeader();
}

// Android's back button closes the chat, like the app's other overlays.
function setOpen(v, fromHistory = false) {
  if (v === open) return;
  if (v) history.pushState({ overlay: "chat" }, "");
  else if (!fromHistory && history.state?.overlay === "chat") history.back();
  open = v;
  panel.hidden = !v;
  document.body.classList.toggle("chat-open", v);
  if (v) { renderPanel(); setTimeout(() => panel.querySelector("textarea")?.focus(), 50); }
  refreshChat();
}

function renderHeader() {
  const ctx = deps.context();
  const el = panel.querySelector(".chat-ctx");
  if (el) el.innerHTML = ctx ? `${deps.icon("book")} About: <b>${esc(ctx.label)}</b>` : `${deps.icon("sparkle")} General question`;
}

function bubble(m, i) {
  if (m.role === "user") return `<div class="msg me">${esc(m.content).replace(/\n/g, "<br>")}</div>`;
  if (m.error) return `<div class="msg err">${esc(m.content)}<button class="btn sm" data-chat="retry">Try again</button></div>`;
  return `<div class="msg ai prose">${safeMd(m.content)}<button class="copy-msg" data-chat="copy" data-i="${i}" aria-label="Copy answer">${deps.icon("copy")}</button></div>`;
}

function renderPanel() {
  const empty = !messages.length;
  const ctx = deps.context();
  const suggestions = ctx
    ? ["Explain this page simply", "Give me an interview question on this", "Walk me through the solution"]
    : ["Explain bias vs variance", "How does attention work?", "Python generators vs lists"];
  panel.innerHTML = `<div class="chat-head">
      <div class="chat-title">${deps.icon("sparkle")} Ask AI</div>
      <button class="btn sm ghost" data-chat="new" ${empty ? "disabled" : ""}>New chat</button>
      <button class="circle" data-chat="close" aria-label="Close">${deps.icon("x")}</button></div>
    <div class="chat-ctx"></div>
    <div class="chat-log">${empty ? `<div class="chat-empty"><p class="small muted">Ask anything. ${ctx ? "Questions about this page use its content." : "Open a lesson to ask about it."}</p>
        <div class="chips wrap">${suggestions.map((s) => `<button class="chip" data-chat="suggest">${esc(s)}</button>`).join("")}</div></div>`
      : messages.map(bubble).join("")}${busy ? `<div class="msg ai typing"><i></i><i></i><i></i></div>` : ""}</div>
    <div class="chat-input"><textarea rows="1" placeholder="Ask a question" ${busy ? "disabled" : ""}></textarea>
      <button class="btn primary send" data-chat="send" ${busy ? "disabled" : ""} aria-label="Send">${deps.icon("arrow")}</button></div>`;
  renderHeader();
  const log = panel.querySelector(".chat-log");
  log.scrollTop = log.scrollHeight;
}

async function onClick(e) {
  const b = e.target.closest("[data-chat]");
  if (!b) return;
  const a = b.dataset.chat;
  if (a === "close") setOpen(false);
  else if (a === "new") { messages = []; renderPanel(); }
  else if (a === "send") send();
  else if (a === "suggest") send(b.textContent);
  else if (a === "retry") { messages = messages.filter((m) => !m.error); ask(); }
  else if (a === "copy") {
    const m = messages[Number(b.dataset.i)];
    if (m) deps.copy(m.content);
  }
}

function contextText() {
  const ctx = deps.context();
  return ctx ? `\n\nThe learner currently has this page open: ${ctx.label}\n<page>\n${ctx.text}\n</page>` : "\n\nThe learner isn't on a specific lesson page right now.";
}

function send(text) {
  if (busy) return;
  const ta = panel.querySelector("textarea");
  const q = String(text ?? ta?.value ?? "").trim();
  if (!q) return;
  messages = messages.filter((m) => !m.error);
  messages.push({ role: "user", content: q });
  if (ta) ta.value = "";
  ask();
}

async function ask() {
  busy = true;
  renderPanel();
  try {
    const cfg = await deps.config();
    const sendable = messages.slice(-MAX_TURNS);
    const reply = await chat(cfg, { system: SYSTEM + contextText(), messages: sendable });
    messages.push({ role: "assistant", content: reply });
  } catch (e) {
    messages.push({ role: "assistant", error: true, content: e instanceof AiError ? e.message : `Something went wrong: ${e.message || e}` });
  } finally {
    busy = false;
    if (open) renderPanel();
  }
}
