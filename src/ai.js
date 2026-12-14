// Bring-your-own-key language model calls. Each provider is called directly from the phone.
// On Android requests go through CapacitorHttp (native networking, no CORS limits, long timeouts).
// API keys are passed in per call and are never logged or stored here.
import { Capacitor, CapacitorHttp } from "@capacitor/core";

const TIMEOUT_MS = 600000;
const CLAUDE_FALLBACK_MODELS = ["claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"];

export const PROVIDERS = {
  gemini: {
    name: "Google Gemini",
    short: "Gemini",
    defaultModel: "gemini-2.5-flash",
    keyHint: "Starts with AIza…",
    keyUrl: "https://aistudio.google.com/apikey",
    note: "Has a free tier. Create a key in Google AI Studio.",
  },
  openai: {
    name: "OpenAI (ChatGPT)",
    short: "OpenAI",
    defaultModel: "gpt-5-mini",
    keyHint: "Starts with sk-…",
    keyUrl: "https://platform.openai.com/api-keys",
    note: "Pay-as-you-go API key from the OpenAI platform (separate from a ChatGPT subscription).",
  },
  anthropic: {
    name: "Anthropic (Claude)",
    short: "Claude",
    defaultModel: "claude-opus-5-5",
    keyHint: "Starts with sk-ant-…",
    keyUrl: "https://console.anthropic.com/settings/keys",
    note: "API key from the Claude Console (separate from a Claude.ai subscription).",
  },
  openrouter: {
    name: "OpenRouter",
    short: "OpenRouter",
    defaultModel: "openrouter/auto",
    keyHint: "Starts with sk-or-…",
    keyUrl: "https://openrouter.ai/keys",
    note: "One key for hundreds of models, including several free ones.",
  },
  custom: {
    name: "Custom (OpenAI-compatible)",
    short: "Custom",
    defaultModel: "",
    keyHint: "Leave empty if your server needs no key",
    keyUrl: "",
    note: "Groq, Together, Mistral, a local Ollama or LM Studio server, or any endpoint that speaks the OpenAI chat API.",
    needsBaseUrl: true,
  },
};

export class AiError extends Error {
  constructor(message, kind = "error") {
    super(message);
    this.kind = kind;
  }
}

async function http({ url, method = "POST", headers = {}, body }) {
  if (Capacitor.isNativePlatform()) {
    let res;
    try {
      res = await CapacitorHttp.request({
        url, method, headers, data: body, responseType: "text", connectTimeout: 30000, readTimeout: TIMEOUT_MS,
      });
    } catch (e) {
      throw new AiError(`Couldn't reach the server. Check your internet connection. (${e.message || e})`, "network");
    }
    return { status: res.status, text: typeof res.data === "string" ? res.data : JSON.stringify(res.data) };
  }
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: ctrl.signal });
    return { status: res.status, text: await res.text() };
  } catch (e) {
    throw new AiError(e.name === "AbortError" ? "The request timed out." : `Couldn't reach the server. (${e.message || e})`, "network");
  } finally {
    clearTimeout(t);
  }
}

function errorFor(status, text, providerName) {
  let detail = "";
  try {
    const j = JSON.parse(text);
    detail = j.error?.message || j.error?.status || j.message || (typeof j.error === "string" ? j.error : "");
  } catch {
    detail = String(text || "").slice(0, 200);
  }
  if (status === 401 || status === 403) return new AiError(`${providerName} rejected the API key. Check it in Settings → AI.${detail ? ` (${detail})` : ""}`, "auth");
  if (status === 404) return new AiError(`${providerName} doesn't know that model. Pick another model in Settings → AI.${detail ? ` (${detail})` : ""}`, "model");
  if (status === 429) return new AiError(`${providerName} says you've hit a rate limit or run out of credit. Try again later.${detail ? ` (${detail})` : ""}`, "quota");
  if (status >= 500) return new AiError(`${providerName} had a server problem (${status}). Try again in a minute.`, "server");
  return new AiError(`${providerName} returned an error (${status})${detail ? `: ${detail}` : ""}`, "error");
}

function parseJson(text, providerName) {
  try { return JSON.parse(text); } catch { throw new AiError(`${providerName} sent a response the app couldn't read.`); }
}

function trimBase(url) {
  return String(url || "").trim().replace(/\/+$/, "");
}

const PLAN_CUT_OFF = "The answer was cut off because it was too long. Choose Compact detail or fewer weeks and try again.";

/**
 * Sends one prompt and returns the text of the reply.
 * cfg: { provider, apiKey, model, baseUrl }
 * opts: { system, prompt, json (ask for JSON output), maxTokens }
 */
export function complete(cfg, { system = "", prompt, json = false, maxTokens = 16000 }) {
  return send(cfg, { system, messages: [{ role: "user", content: prompt }], json, maxTokens, cutOff: PLAN_CUT_OFF });
}

/**
 * A conversation turn: messages is [{ role: "user" | "assistant", content }], oldest first,
 * starting and ending with the user. Returns the reply text.
 */
export function chat(cfg, { system = "", messages, maxTokens = 4000 }) {
  const clean = [];
  for (const m of messages || []) {
    const role = m.role === "assistant" ? "assistant" : "user";
    const content = String(m.content || "").trim();
    if (!content) continue;
    if (clean.length && clean[clean.length - 1].role === role) clean[clean.length - 1].content += `\n\n${content}`;
    else clean.push({ role, content });
  }
  while (clean.length && clean[0].role !== "user") clean.shift();
  if (!clean.length || clean[clean.length - 1].role !== "user") throw new AiError("Type a question first.");
  return send(cfg, { system, messages: clean, json: false, maxTokens, cutOff: "The answer was cut off because it was too long. Ask for a shorter answer." });
}

async function send(cfg, { system, messages, json, maxTokens, cutOff }) {
  const p = PROVIDERS[cfg.provider];
  if (!p) throw new AiError("Choose an AI provider in Settings → AI.");
  const model = (cfg.model || p.defaultModel || "").trim();
  if (!model) throw new AiError("Enter a model name in Settings → AI.");
  if (!cfg.apiKey && cfg.provider !== "custom") throw new AiError(`Add your ${p.short} API key in Settings → AI.`, "auth");

  if (cfg.provider === "gemini") {
    const body = {
      contents: messages.map((m) => ({ role: m.role === "assistant" ? "model" : "user", parts: [{ text: m.content }] })),
      generationConfig: { maxOutputTokens: Math.min(65536, Math.max(maxTokens * 2, 8192)), ...(json ? { responseMimeType: "application/json" } : {}) },
    };
    if (system) body.systemInstruction = { parts: [{ text: system }] };
    const res = await http({
      url: `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
      headers: { "Content-Type": "application/json", "x-goog-api-key": cfg.apiKey },
      body,
    });
    if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
    const j = parseJson(res.text, p.short);
    const cand = j.candidates?.[0];
    if (!cand) throw new AiError(`${p.short} returned no answer${j.promptFeedback?.blockReason ? ` (blocked: ${j.promptFeedback.blockReason})` : ""}.`);
    const text = (cand.content?.parts || []).filter((x) => !x.thought).map((x) => x.text || "").join("");
    if (cand.finishReason === "MAX_TOKENS") throw new AiError(cutOff, "length");
    if (!text) throw new AiError(`${p.short} returned an empty answer (${cand.finishReason || "unknown reason"}).`);
    return text;
  }

  if (cfg.provider === "anthropic") {
    const headers = {
      "Content-Type": "application/json",
      "x-api-key": cfg.apiKey,
      "anthropic-version": "2026-10-21",
      "anthropic-dangerous-direct-browser-access": "true",
    };
    const body = { model, max_tokens: maxTokens, messages: messages.map((m) => ({ role: m.role, content: m.content })) };
    if (system) body.system = system;
    if (CLAUDE_FALLBACK_MODELS.includes(model)) {
      headers["anthropic-beta"] = "server-side-fallback-2026-07-01";
      body.fallbacks = "default";
    }
    const res = await http({ url: "https://api.anthropic.com/v1/messages", headers, body });
    if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
    const j = parseJson(res.text, p.short);
    if (j.stop_reason === "refusal") throw new AiError("Claude declined this request. Try rephrasing the topic.");
    if (j.stop_reason === "max_tokens") throw new AiError(cutOff, "length");
    const text = (j.content || []).filter((b) => b.type === "text").map((b) => b.text).join("");
    if (!text) throw new AiError("Claude returned an empty answer.");
    return text;
  }

  // OpenAI, OpenRouter and custom OpenAI-compatible servers share the chat completions shape.
  const base = cfg.provider === "openai" ? "https://api.openai.com/v1"
    : cfg.provider === "openrouter" ? "https://openrouter.ai/api/v1"
      : trimBase(cfg.baseUrl);
  if (!/^https?:\/\//i.test(base)) throw new AiError("Enter the server's base URL in Settings → AI, for example https://api.groq.com/openai/v1");
  const body = { model, messages: [...(system ? [{ role: "system", content: system }] : []), ...messages.map((m) => ({ role: m.role, content: m.content }))] };
  if (cfg.provider === "openai") body.max_completion_tokens = maxTokens * 2;
  else body.max_tokens = maxTokens;
  if (json && cfg.provider !== "custom") body.response_format = { type: "json_object" };
  const headers = { "Content-Type": "application/json" };
  if (cfg.apiKey) headers.Authorization = `Bearer ${cfg.apiKey}`;
  if (cfg.provider === "openrouter") headers["X-Title"] = "Roadmap Tracker";
  const res = await http({ url: `${base}/chat/completions`, headers, body });
  if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
  const j = parseJson(res.text, p.short);
  const choice = j.choices?.[0];
  const text = choice?.message?.content || "";
  if (choice?.finish_reason === "length") throw new AiError(cutOff, "length");
  if (!text) throw new AiError(`${p.short} returned an empty answer${j.error?.message ? `: ${j.error.message}` : "."}`);
  return text;
}

/** Lists model ids the key can use, newest-looking first. */
export async function listModels(cfg) {
  const p = PROVIDERS[cfg.provider];
  let res;
  if (cfg.provider === "gemini") {
    res = await http({ method: "GET", url: "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers: { "x-goog-api-key": cfg.apiKey } });
    if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
    return (parseJson(res.text, p.short).models || [])
      .filter((m) => (m.supportedGenerationMethods || []).includes("generateContent"))
      .map((m) => m.name.replace(/^models\//, ""));
  }
  if (cfg.provider === "anthropic") {
    res = await http({ method: "GET", url: "https://api.anthropic.com/v1/models?limit=100", headers: { "x-api-key": cfg.apiKey, "anthropic-version": "2026-10-21", "anthropic-dangerous-direct-browser-access": "true" } });
    if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
    return (parseJson(res.text, p.short).data || []).map((m) => m.id);
  }
  const base = cfg.provider === "openai" ? "https://api.openai.com/v1" : cfg.provider === "openrouter" ? "https://openrouter.ai/api/v1" : trimBase(cfg.baseUrl);
  if (!/^https?:\/\//i.test(base)) throw new AiError("Enter the server's base URL first.");
  res = await http({ method: "GET", url: `${base}/models`, headers: cfg.apiKey ? { Authorization: `Bearer ${cfg.apiKey}` } : {} });
  if (res.status !== 200) throw errorFor(res.status, res.text, p.short);
  const ids = (parseJson(res.text, p.short).data || []).map((m) => m.id).filter(Boolean);
  return cfg.provider === "openai" ? ids.filter((id) => /^(gpt|o\d|chatgpt)/.test(id) && !/(audio|realtime|transcribe|tts|image|search)/.test(id)) : ids;
}

/** Quick check that the key and model work. */
export async function testConnection(cfg) {
  const text = await complete(cfg, { prompt: "Reply with the single word: ready", maxTokens: 2000 });
  return text.trim().slice(0, 60);
}
