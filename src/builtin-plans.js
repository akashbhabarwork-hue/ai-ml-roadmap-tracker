// Plans that ship inside the app (www/plans/*.json), so they're there without an import.
// A built-in plan is installed once. When the app ships a newer version, the phone's copy is
// upgraded in place: progress, notes, AI explanations and any quiz questions or flashcards the
// user added are kept, and the new lesson text, dates and worked solutions come in.

export const BUILTIN_PLANS = [
  { builtinId: "ai-ml-12w", file: "plans/ai-ml-12-week.json", title: "12-week Python and AI/ML interview plan" },
];

export const builtinPlanId = (builtinId) => `builtin-${builtinId}`;

/** The installed plan for a built-in entry: same builtin id, or a manual import of the same plan by title. */
export function findBuiltin(plans, entry) {
  return plans.find((p) => p.builtinId === entry.builtinId) || plans.find((p) => !p.builtinId && p.title === entry.title) || null;
}

/**
 * Merges a newer shipped plan into the user's copy. Returns a new plan object.
 * Lesson ids are positional (m1l1, m1l2 …), so progress keyed by lesson id carries over.
 */
export function upgradePlan(existing, shipped) {
  const oldLessons = new Map();
  for (const m of existing.modules || []) for (const l of m.lessons || []) oldLessons.set(l.id, l);
  const modules = shipped.modules.map((m) => ({
    ...m,
    lessons: m.lessons.map((l) => {
      const old = oldLessons.get(l.id);
      if (!old) return l;
      const merged = { ...l };
      if (old.aiNotes) merged.aiNotes = old.aiNotes;
      if ((old.quiz || []).length > (l.quiz || []).length) merged.quiz = old.quiz;
      if ((old.flashcards || []).length > (l.flashcards || []).length) merged.flashcards = old.flashcards;
      return merged;
    }),
  }));
  const { id, source, createdAt, progress } = existing;
  return { ...shipped, modules, id, source: source || "built-in", createdAt, updatedAt: new Date().toISOString(), progress };
}

/**
 * Decides what to do for one built-in plan.
 * installed: settings.builtinPlans (builtinId → version installed, or "removed").
 * Returns { action: "none" | "install" | "upgrade", plan? }.
 */
export function builtinAction(plans, installed, entry, shipped) {
  const have = findBuiltin(plans, entry);
  if (have) {
    if ((have.version || 0) >= (shipped.version || 0) && have.builtinId) return { action: "none" };
    return { action: "upgrade", plan: upgradePlan(have, shipped) };
  }
  if (installed?.[entry.builtinId] === "removed") return { action: "none" };
  if (installed?.[entry.builtinId] && installed[entry.builtinId] !== "removed") {
    // It was installed on this phone before and isn't here now: it was deleted, so leave it out.
    return { action: "none" };
  }
  return { action: "install" };
}

/** Number of lessons planned up to and including the given day (YYYY-MM-DD); null if the plan has no dates. */
export function lessonsDueBy(plan, day) {
  let dated = 0, due = 0;
  for (const m of plan.modules || []) for (const l of m.lessons || []) {
    if (!l.date) continue;
    dated++;
    if (l.date <= day) due++;
  }
  return dated ? due : null;
}
