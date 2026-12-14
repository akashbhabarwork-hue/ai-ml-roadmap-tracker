// Learning-plan format ("learnplan/v1"): the prompt that asks any AI for a plan, and the parser
// that turns the AI's answer back into a plan the app can trust. The same parser is used for
// answers from a connected API key and for answers pasted in by hand.

export const SCHEMA_ID = "learnplan/v1";
export const LEVELS = ["beginner", "intermediate", "advanced"];
const RESOURCE_TYPES = ["video", "article", "docs", "course", "practice", "book", "tool"];
const LIMITS = { modules: 40, lessonsPerModule: 40, lessons: 300, quiz: 12, cards: 20, resources: 12, text: 20000, solutions: 8, code: 12000 };
const SOLUTION_KINDS = ["ml", "dsa", "other"];
const isoDate = (v) => (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v.trim()) && !Number.isNaN(Date.parse(v.trim())) ? v.trim() : "");

/** Worked solutions for a lesson's practice: [{ title, kind, approach, code, output, complexity, url }]. */
export function normalizeSolutions(list, path, warnings) {
  const out = [];
  (Array.isArray(list) ? list : []).slice(0, LIMITS.solutions).forEach((s, i) => {
    if (!s || typeof s !== "object") { warnings.push(`${path}[${i}] skipped: not an object`); return; }
    const code = typeof s.code === "string" ? s.code.replace(/\r\n/g, "\n").replace(/\s+$/, "") : "";
    const approach = str(s.approach ?? s.explanation);
    if (!code && !approach) { warnings.push(`${path}[${i}] skipped: needs "code" or "approach"`); return; }
    const kind = SOLUTION_KINDS.includes(str(s.kind).toLowerCase()) ? str(s.kind).toLowerCase() : "other";
    out.push({
      title: cap(str(s.title) || "Solution", 300),
      kind,
      approach: cap(approach, 4000),
      code: cap(code, LIMITS.code),
      output: cap(typeof s.output === "string" ? s.output.replace(/\s+$/, "") : "", 3000),
      complexity: cap(str(s.complexity), 300),
      url: safeUrl(s.url || ""),
    });
  });
  return out;
}

const DETAIL = {
  compact: { words: "60-120", quiz: 2, cards: 2, resources: "1-2" },
  standard: { words: "150-250", quiz: 3, cards: 3, resources: "2-3" },
  deep: { words: "250-400", quiz: 4, cards: 4, resources: "3-4" },
};

export function planShape(lessonsPerModule = 5, d = DETAIL.standard) {
  return `{
  "schema": "${SCHEMA_ID}",
  "title": "string, short plan name",
  "topic": "string",
  "level": "beginner | intermediate | advanced",
  "summary": "string, 1-2 sentences",
  "durationWeeks": number,
  "minutesPerDay": number,
  "outcomes": ["string, what the learner can do at the end", "..."],
  "prerequisites": ["string", "..."],
  "modules": [
    {
      "title": "string, e.g. Week 1: Foundations of X",
      "summary": "string",
      "lessons": [
        {
          "title": "string",
          "minutes": number,
          "objectives": ["string", "..."],
          "content": "string, Markdown explanation of ${d.words} words that actually teaches the idea",
          "keyPoints": ["string", "..."],
          "resources": [{ "title": "string", "url": "https://...", "type": "video | article | docs | course | practice | book | tool" }],
          "practice": "string, a concrete exercise to do now",
          "quiz": [{ "q": "string", "options": ["A", "B", "C", "D"], "answer": 0, "explanation": "string" }],
          "flashcards": [{ "front": "string", "back": "string" }]
        }
      ],
      "project": { "title": "string", "brief": "string", "steps": ["string", "..."] }
    }
  ],
  "capstone": { "title": "string", "brief": "string", "steps": ["string", "..."] }
}
(${lessonsPerModule} lessons per module; ${d.quiz} quiz questions and ${d.cards} flashcards per lesson.)`;
}

/** Builds the prompt for a full plan. o: { topic, goal, level, weeks, daysPerWeek, minutesPerDay, detail, background, style } */
export function buildPlanPrompt(o) {
  const d = DETAIL[o.detail] || DETAIL.standard;
  const weeks = clampInt(o.weeks, 1, 26, 4);
  const days = clampInt(o.daysPerWeek, 1, 7, 5);
  const style = { balanced: "a balance of theory and hands-on practice", theory: "conceptual understanding first, with practice to confirm it", "hands-on": "hands-on practice first, with just enough theory" }[o.style] || "a balance of theory and hands-on practice";
  return `You are an expert curriculum designer and tutor. Create a complete, guided self-study plan.

LEARNER
- Topic: ${o.topic}
- Goal: ${o.goal || "Understand the topic well enough to use it confidently"}
- Current level: ${o.level || "beginner"}
- Background: ${o.background || "not specified"}
- Time: ${weeks} week(s), ${days} study day(s) per week, about ${clampInt(o.minutesPerDay, 10, 240, 40)} minutes per day
- Teaching style: ${style}

STRUCTURE
- Exactly ${weeks} module(s), one per week, in a logical order that builds on itself.
- Exactly ${days} lesson(s) per module; one lesson is one study day.
- Every lesson's "content" teaches the idea directly in ${d.words} words of Markdown (no headings above ###), so the learner can study from the app alone.
- ${d.quiz} multiple-choice quiz question(s) per lesson with 4 options each. "answer" is the 0-based index of the correct option. Explain why in "explanation".
- ${d.cards} flashcard(s) per lesson for spaced-repetition review.
- ${d.resources} resource(s) per lesson. Use only well-known, stable sources (official documentation, Wikipedia, freeCodeCamp, Khan Academy, MDN, university course pages). For videos, use a YouTube search URL like https://www.youtube.com/results?search_query=channel+name+topic instead of a direct video link, so the link never breaks.
- Add a small hands-on "project" to each module where it makes sense, and one "capstone" for the whole plan.

OUTPUT RULES
- Reply with ONE JSON object only. No introduction, no explanation, no Markdown code fences.
- Use exactly these keys and types:
${planShape(days, d)}
- Use plain double quotes. Escape quotes and newlines inside strings properly. No comments, no trailing commas.`;
}

export function lessonExplainPrompt(plan, lesson) {
  return `I'm studying "${plan.topic || plan.title}" (${plan.level || "beginner"} level). Teach me this lesson in more depth: "${lesson.title}".

What I already have:
${(lesson.keyPoints || []).map((k) => `- ${k}`).join("\n") || "- (no notes yet)"}

Give me: a plain-language explanation, a worked example, a common misconception and how to avoid it, and a 3-line summary I can memorise. Use Markdown with short paragraphs and ### headings. Keep it under 600 words.`;
}

export function lessonQuizPrompt(plan, lesson, count = 5) {
  return `Write ${count} new multiple-choice questions to test my understanding of "${lesson.title}" (topic: ${plan.topic || plan.title}, ${plan.level || "beginner"} level). Make them about reasoning and application, not trivia.

Reply with ONE JSON object only, no code fences:
{ "quiz": [ { "q": "string", "options": ["A", "B", "C", "D"], "answer": 0, "explanation": "string" } ] }
"answer" is the 0-based index of the correct option.`;
}

export function lessonCardsPrompt(plan, lesson, count = 6) {
  return `Write ${count} flashcards for spaced-repetition review of "${lesson.title}" (topic: ${plan.topic || plan.title}). One idea per card; the back is a short, precise answer.

Reply with ONE JSON object only, no code fences:
{ "flashcards": [ { "front": "string", "back": "string" } ] }`;
}

// ---------- parsing ----------

function clampInt(v, min, max, dflt) {
  const n = Math.round(Number(v));
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : dflt;
}

/** Finds the JSON object inside an AI answer (handles code fences, chatter before/after). */
export function extractJson(text) {
  let s = String(text || "").replace(/^﻿/, "").trim();
  if (!s) throw new Error("The answer is empty. Paste the AI's full reply.");
  const fences = [...s.matchAll(/```[a-zA-Z]*\s*\n?([\s\S]*?)```/g)].map((m) => m[1].trim()).filter((b) => b.startsWith("{") || b.startsWith("["));
  if (fences.length) s = fences.sort((a, b) => b.length - a.length)[0];
  const first = s.indexOf("{");
  const last = s.lastIndexOf("}");
  if (first === -1) throw new Error("No JSON found. Ask the AI to reply with the JSON object only.");
  if (last < first) throw new Error("The JSON looks cut off (no closing brace). The AI probably ran out of space: ask it to continue, or choose Compact detail.");
  const candidate = s.slice(first, last + 1);
  const attempts = [
    candidate,
    candidate.replace(/,\s*([}\]])/g, "$1"),
    candidate.replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/,\s*([}\]])/g, "$1"),
  ];
  let lastErr;
  for (const a of attempts) {
    try { return JSON.parse(a); } catch (e) { lastErr = e; }
  }
  throw new Error(`The JSON isn't valid: ${describeJsonError(lastErr, attempts[0])}`);
}

function describeJsonError(err, src) {
  const msg = String(err?.message || err);
  const m = msg.match(/position (\d+)/);
  if (!m) return msg;
  const pos = Number(m[1]);
  const before = src.slice(0, pos);
  const line = before.split("\n").length;
  const snippet = src.slice(Math.max(0, pos - 30), pos + 30).replace(/\s+/g, " ");
  return `${msg.replace(/ in JSON at position \d+.*$/, "")} near line ${line}: “…${snippet}…”`;
}

const str = (v) => (typeof v === "string" ? v.trim() : typeof v === "number" ? String(v) : "");
const strList = (v, max = 30) => (Array.isArray(v) ? v.map(str).filter(Boolean).slice(0, max) : typeof v === "string" && v.trim() ? [v.trim()] : []);
const cap = (s, n = LIMITS.text) => (s.length > n ? s.slice(0, n) : s);

export function safeUrl(u) {
  try {
    const url = new URL(String(u).trim());
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
  } catch { return ""; }
}

function parseAnswer(ans, options) {
  if (typeof ans === "number" && Number.isInteger(ans)) return ans;
  const s = str(ans);
  if (/^\d+$/.test(s)) return Number(s);
  if (/^[A-Fa-f]$/.test(s)) return s.toUpperCase().charCodeAt(0) - 65;
  const i = options.findIndex((o) => o.toLowerCase() === s.toLowerCase());
  return i;
}

export function normalizeQuiz(list, path, errors, warnings) {
  const out = [];
  (Array.isArray(list) ? list : []).slice(0, LIMITS.quiz).forEach((q, i) => {
    const p = `${path}[${i}]`;
    if (!q || typeof q !== "object") { warnings.push(`${p} skipped: not an object`); return; }
    const question = str(q.q ?? q.question);
    const options = strList(q.options ?? q.choices, 6);
    if (!question) { warnings.push(`${p} skipped: no question text`); return; }
    if (options.length < 2) { warnings.push(`${p} skipped: needs at least 2 options`); return; }
    let a = parseAnswer(q.answer ?? q.correct ?? q.answerIndex, options);
    if (a === options.length && a >= 1) a -= 1; // tolerate 1-based answers when 0-based would be out of range
    if (!(a >= 0 && a < options.length)) { warnings.push(`${p} skipped: "answer" must be the 0-based index of the correct option`); return; }
    out.push({ q: cap(question, 1000), options: options.map((o) => cap(o, 400)), answer: a, explanation: cap(str(q.explanation ?? q.why), 2000) });
  });
  return out;
}

export function normalizeCards(list, path, warnings) {
  const out = [];
  (Array.isArray(list) ? list : []).slice(0, LIMITS.cards).forEach((c, i) => {
    const front = str(c?.front ?? c?.q ?? c?.question);
    const back = str(c?.back ?? c?.a ?? c?.answer);
    if (!front || !back) { warnings.push(`${path}[${i}] skipped: needs "front" and "back"`); return; }
    out.push({ front: cap(front, 1000), back: cap(back, 2000) });
  });
  return out;
}

function normalizeProject(p) {
  if (!p || typeof p !== "object") return null;
  const title = str(p.title);
  if (!title) return null;
  return { title: cap(title, 200), brief: cap(str(p.brief ?? p.description)), steps: strList(p.steps, 20) };
}

/**
 * Validates and normalises a parsed plan object.
 * Returns { plan, errors, warnings }. plan is null when there are errors.
 */
export function validatePlan(raw) {
  const errors = [];
  const warnings = [];
  let obj = raw;
  if (obj && typeof obj === "object" && !Array.isArray(obj) && obj.plan && typeof obj.plan === "object") obj = obj.plan;
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return { plan: null, errors: ["The JSON must be one object with a \"modules\" list."], warnings };
  if (obj.schema && obj.schema !== SCHEMA_ID) warnings.push(`"schema" is "${obj.schema}", expected "${SCHEMA_ID}". Importing anyway.`);

  const title = str(obj.title) || str(obj.topic);
  if (!title) errors.push(`"title" is missing.`);
  let modules = obj.modules ?? obj.weeks;
  if (!Array.isArray(modules) || !modules.length) {
    errors.push(`"modules" must be a non-empty list.`);
    modules = [];
  }
  if (modules.length > LIMITS.modules) { warnings.push(`Only the first ${LIMITS.modules} modules were kept.`); modules = modules.slice(0, LIMITS.modules); }

  let lessonCount = 0;
  const outModules = modules.map((m, mi) => {
    const mp = `modules[${mi}]`;
    if (!m || typeof m !== "object") { errors.push(`${mp} must be an object.`); return null; }
    const mt = str(m.title);
    if (!mt) errors.push(`${mp}.title is missing.`);
    let lessons = m.lessons ?? m.days;
    if (!Array.isArray(lessons) || !lessons.length) { errors.push(`${mp}.lessons must be a non-empty list.`); lessons = []; }
    if (lessons.length > LIMITS.lessonsPerModule) { warnings.push(`${mp}: only the first ${LIMITS.lessonsPerModule} lessons were kept.`); lessons = lessons.slice(0, LIMITS.lessonsPerModule); }
    const outLessons = lessons.map((l, li) => {
      const lp = `${mp}.lessons[${li}]`;
      if (!l || typeof l !== "object") { errors.push(`${lp} must be an object.`); return null; }
      const lt = str(l.title);
      if (!lt) errors.push(`${lp}.title is missing.`);
      lessonCount++;
      const resources = [];
      (Array.isArray(l.resources) ? l.resources : []).slice(0, LIMITS.resources).forEach((r, ri) => {
        const url = safeUrl(typeof r === "string" ? r : r?.url);
        if (!url) { warnings.push(`${lp}.resources[${ri}] skipped: not an http(s) link`); return; }
        const type = RESOURCE_TYPES.includes(str(r?.type).toLowerCase()) ? str(r.type).toLowerCase() : /youtube|youtu\.be|vimeo/.test(url) ? "video" : "article";
        resources.push({ title: cap(str(r?.title) || url, 300), url, type });
      });
      return {
        id: `m${mi + 1}l${li + 1}`,
        title: cap(lt, 300),
        minutes: clampInt(l.minutes, 5, 480, clampInt(obj.minutesPerDay, 5, 480, 40)),
        objectives: strList(l.objectives, 12),
        content: cap(str(l.content ?? l.explanation ?? l.lesson)),
        keyPoints: strList(l.keyPoints ?? l.key_points, 15),
        resources,
        practice: cap(str(l.practice ?? l.exercise), 5000),
        ...(isoDate(l.date) ? { date: isoDate(l.date) } : {}),
        solutions: normalizeSolutions(l.solutions, `${lp}.solutions`, warnings),
        quiz: normalizeQuiz(l.quiz, `${lp}.quiz`, errors, warnings),
        flashcards: normalizeCards(l.flashcards, `${lp}.flashcards`, warnings),
      };
    }).filter(Boolean);
    return { id: `m${mi + 1}`, title: cap(mt, 300), summary: cap(str(m.summary), 3000), lessons: outLessons, project: normalizeProject(m.project) };
  }).filter(Boolean);

  if (lessonCount > LIMITS.lessons) errors.push(`The plan has ${lessonCount} lessons; the limit is ${LIMITS.lessons}. Ask for fewer weeks.`);
  if (errors.length) return { plan: null, errors: errors.slice(0, 25), warnings };

  const level = LEVELS.includes(str(obj.level).toLowerCase()) ? str(obj.level).toLowerCase() : "beginner";
  const plan = {
    schema: SCHEMA_ID,
    title: cap(title, 200),
    topic: cap(str(obj.topic) || title, 200),
    level,
    summary: cap(str(obj.summary ?? obj.description), 3000),
    durationWeeks: clampInt(obj.durationWeeks ?? obj.weeks?.length, 1, 52, outModules.length),
    minutesPerDay: clampInt(obj.minutesPerDay, 5, 480, 40),
    outcomes: strList(obj.outcomes, 15),
    prerequisites: strList(obj.prerequisites, 15),
    modules: outModules,
    capstone: normalizeProject(obj.capstone),
  };
  if (isoDate(obj.startDate)) plan.startDate = isoDate(obj.startDate);
  if (/^[a-z0-9-]{3,60}$/.test(str(obj.builtinId))) plan.builtinId = str(obj.builtinId);
  if (Number.isInteger(obj.version) && obj.version > 0) plan.version = obj.version;
  const noQuiz = outModules.every((m) => m.lessons.every((l) => !l.quiz.length));
  if (noQuiz) warnings.push("No quiz questions were found. You can add some later from any lesson.");
  return { plan, errors, warnings };
}

/** Text in → { plan, errors, warnings }. Never throws. */
export function parsePlanText(text) {
  let raw;
  try { raw = extractJson(text); } catch (e) { return { plan: null, errors: [e.message], warnings: [] }; }
  return validatePlan(raw);
}

/** Parses an AI answer that should contain {"quiz": [...]} or {"flashcards": [...]}. */
export function parseExtras(text, kind) {
  const warnings = [];
  const errors = [];
  let raw;
  try { raw = extractJson(text.trim().startsWith("[") ? `{"${kind}": ${text.trim()}}` : text); } catch (e) { return { items: [], errors: [e.message], warnings }; }
  const list = raw?.[kind] ?? (Array.isArray(raw) ? raw : null);
  if (!Array.isArray(list)) return { items: [], errors: [`Expected a "${kind}" list.`], warnings };
  const items = kind === "quiz" ? normalizeQuiz(list, kind, errors, warnings) : normalizeCards(list, kind, warnings);
  if (!items.length) errors.push(`No usable ${kind === "quiz" ? "questions" : "flashcards"} found.`);
  return { items, errors, warnings };
}

export function planStats(plan) {
  const lessons = plan.modules.reduce((a, m) => a + m.lessons.length, 0);
  const quiz = plan.modules.reduce((a, m) => a + m.lessons.reduce((b, l) => b + l.quiz.length, 0), 0);
  const cards = plan.modules.reduce((a, m) => a + m.lessons.reduce((b, l) => b + l.flashcards.length, 0), 0);
  const minutes = plan.modules.reduce((a, m) => a + m.lessons.reduce((b, l) => b + (l.minutes || 0), 0), 0);
  return { modules: plan.modules.length, lessons, quiz, cards, minutes };
}

/** Plan JSON for sharing/export, without the learner's progress. */
export function exportablePlan(plan) {
  const { id, progress, createdAt, updatedAt, source, ...rest } = plan;
  return { ...rest, schema: SCHEMA_ID, modules: plan.modules.map(({ id: _m, ...m }) => ({ ...m, lessons: m.lessons.map(({ id: _l, aiNotes, ...l }) => l) })) };
}
