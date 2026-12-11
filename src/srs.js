// Spaced repetition (Leitner boxes) for flashcards from every learning plan.
// A card moves up one box when you remember it and back to box 1 when you don't.
const INTERVAL_DAYS = [0, 1, 2, 4, 8, 16, 32];
export const MAX_BOX = INTERVAL_DAYS.length - 1;

export function dayKey(d = new Date()) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function addDays(key, n) {
  const [y, m, d] = key.split("-").map(Number);
  return dayKey(new Date(y, m - 1, d + n));
}

/** Cards of finished lessons that are due today, across all plans. */
export function dueCards(plans, today = dayKey()) {
  const out = [];
  for (const plan of plans) {
    const prog = plan.progress || {};
    for (const m of plan.modules) {
      for (const l of m.lessons) {
        if (!prog.lessons?.[l.id]?.done) continue;
        l.flashcards.forEach((c, i) => {
          const id = `${l.id}c${i + 1}`;
          const st = prog.cards?.[id];
          if (!st || st.due <= today) out.push({ planId: plan.id, planTitle: plan.title, lessonId: l.id, lessonTitle: l.title, cardId: id, front: c.front, back: c.back, box: st?.box || 0 });
        });
      }
    }
  }
  return out;
}

/** Records an answer. Returns the new state for the card. */
export function grade(plan, cardId, remembered, today = dayKey()) {
  plan.progress ||= {};
  plan.progress.cards ||= {};
  const prev = plan.progress.cards[cardId] || { box: 0 };
  const box = remembered ? Math.min(MAX_BOX, prev.box + 1) : 1;
  const next = { box, due: addDays(today, INTERVAL_DAYS[box]), last: today };
  plan.progress.cards[cardId] = next;
  plan.progress.reviews = (plan.progress.reviews || 0) + 1;
  return next;
}

export function masteredCount(plans) {
  let n = 0;
  for (const p of plans) for (const st of Object.values(p.progress?.cards || {})) if (st.box >= 4) n++;
  return n;
}
