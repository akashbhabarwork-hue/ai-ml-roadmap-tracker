# Roadmap Tracker

Android app for guided self-learning. It ships with the 12-week AI/ML Engineer interview roadmap (daily tasks, weekly rubric scoring, notes and journal, Saturday projects, audio recordings) and can turn any other topic into a guided plan with lessons, quizzes and spaced-repetition flashcards. Everything is backed up to Google Drive.

## Install

1. Open the latest release in this repo and download `RoadmapTracker-1.0.N.apk` on your phone.
2. Tap it. If Android asks, allow installs from your browser or Files app.
3. Updates install over the top and keep your data, because every build is signed with the same key (stored in this repo's Actions secrets).

## Features

### Learn any topic (2.0)

- **Learning plans**: Learn → New learning plan. Pick a topic, goal, level, weeks, days a week, minutes a day, detail and teaching style.
  - **With an API key** (Settings → AI assistant): Gemini, OpenAI, Claude, OpenRouter or any OpenAI-compatible endpoint generates the plan in one tap.
  - **Without a key**: copy the generated prompt into any AI chat (ChatGPT, Gemini, Claude, Copilot…), then paste the reply into Learn → Import. The app checks it against the `learnplan/v1` schema (`src/plan-schema.js`) and shows clear errors plus a copyable "fix it" message for the AI.
- **Guided lessons**: each lesson runs Learn → Practice → Quiz → Reflect, with safe Markdown content, key points, resources, a practice task, a quiz with explanations, a confidence rating, notes and recorded explanations. "Explain it more deeply", "More questions" and "More flashcards" work through the API key or copy and paste.
- **Flashcard review**: cards from finished lessons come back on a Leitner schedule (1, 2, 4, 8, 16, 32 days).
- **Tracks**: switch Home between the roadmap and any plan; pace (ahead, on track, behind), export a plan as JSON, reset or delete it.
- **Study time**: daily study minutes against a goal (20/40/60/90 min) on Stats.
- **API keys** are encrypted with an Android Keystore key (AES-256-GCM, `SecureKeysPlugin.java`), sent only to the provider you chose, and never included in backups.
- **Light and dark themes** (Settings → Appearance).

### AI/ML interview roadmap

- **Topic guides**: every Mon–Fri topic (60 in total) opens a page with a subtopic checklist, what interviewers probe, common mistakes, and videos, docs and practice links (`src/topics/`).

- **Daily Quiz**: 5 timed multiple-choice questions from the weeks you've reached, with explanations, XP and a streak.
- **Mock drill**: one interview question, a 2-minute recorded answer, then a confidence rating.
- **Focus timer**: 25/40/60-minute sessions with keep-awake and a finish notification.
- **Reminders**: a daily study notification at the time you choose.

- **Today**: works out your current week and day from the Week 1 start date and shows today's 40-minute task.
- **Plan**: all 12 weeks with daily checkboxes, Saturday project, Sunday checklist, interview questions (confidence 1–5 plus recorded answers), the 0–2 evaluation rubric and the "Pass if" check.
- **Notes**: searchable notes with a one-tap Sunday journal template.
- **Projects**: the 11 Saturday projects pre-filled with their briefs, plus your own. Status, repo link, results, notes and explanation audio.
- **Audio**: record, play, rename, share and delete recordings, linked to weeks, questions or projects.
- **Google Drive backup**: Settings → Back up to Google Drive writes one JSON file (including audio) and opens the share sheet. Choose **Drive**. To restore on a new phone, use Settings → Restore and pick the file from Drive.

## Build

Pushing to `main` runs `.github/workflows/build-apk.yml`, which builds the web app (`src/` → `www/app.js` with esbuild), syncs it into the Capacitor Android project, builds a signed release APK and publishes it as a GitHub release. Pull requests run the same build and upload the APK as a workflow artifact, without publishing a release.

Local build (needs Node 22, JDK 21, Android SDK):

```
npm ci
npm run sync
cd android && ./gradlew assembleDebug
```

Roadmap content lives in `src/roadmap.json`.
