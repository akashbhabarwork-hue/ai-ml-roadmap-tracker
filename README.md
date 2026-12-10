# Roadmap Tracker

Android app for the 12-week AI/ML Engineer interview roadmap: daily tasks, weekly rubric scoring, notes and journal, Saturday projects, and audio recordings, with backup to Google Drive.

## Install

1. Open the latest release in this repo and download `RoadmapTracker-1.0.N.apk` on your phone.
2. Tap it. If Android asks, allow installs from your browser or Files app.
3. Updates install over the top and keep your data, because every build is signed with the same key (stored in this repo's Actions secrets).

## Features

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

Pushing to `main` runs `.github/workflows/build-apk.yml`, which builds the web app (`src/` → `www/app.js` with esbuild), syncs it into the Capacitor Android project, builds a signed release APK and publishes it as a GitHub release.

Local build (needs Node 22, JDK 21, Android SDK):

```
npm ci
npm run sync
cd android && ./gradlew assembleDebug
```

Roadmap content lives in `src/roadmap.json`.
