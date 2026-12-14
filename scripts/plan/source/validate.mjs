import fs from 'fs';
import { validatePlan, parsePlanText } from '/home/claude/akashbhabarwork-hue/ai-ml-roadmap-tracker/src/plan-schema.js';
const text = fs.readFileSync('/mnt/project-files/learning-plan/ai-ml-12-week-plan.json', 'utf8');
const parsed = parsePlanText(text);
console.log('parse keys', Object.keys(parsed));
const r = parsed.plan ? parsed : validatePlan(JSON.parse(text));
console.log('errors', r.errors, 'warnings', r.warnings);
const p = r.plan;
let L=0,Q=0,C=0,R=0; for (const m of p.modules){ for (const l of m.lessons){L++;Q+=l.quiz.length;C+=l.flashcards.length;R+=l.resources.length;} }
console.log('modules',p.modules.length,'lessons',L,'quiz',Q,'cards',C,'resources',R,'weeks',p.durationWeeks,'min',p.minutesPerDay);
console.log(p.modules[0].lessons[0].title, '|', p.modules[11].lessons[5].title, '|', p.modules[11].project.title);
