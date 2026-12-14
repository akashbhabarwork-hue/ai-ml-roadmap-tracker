# Roadmap Tracker

Android app and website for guided self-learning. It ships with the 12-week Python and AI/ML interview plan (built in, starting Mon 14 Dec 2026, with a worked solution for every practice exercise), the original 12-week AI/ML Engineer interview roadmap (daily tasks, weekly rubric scoring, notes and journal, Saturday projects, audio recordings) and can turn any other topic into a guided plan with lessons, quizzes and spaced-repetition flashcards. You can add photos and sketches of your handwritten notes, and keep everything in a Google Drive folder that syncs between your phone and the web version. You can attach your own videos, YouTube links, PDFs, slides and notes to any topic, and run Python or JavaScript in the built-in Code lab.

## Install

1. Open the latest release in this repo and download `RoadmapTracker-1.0.N.apk` on your phone.
2. Tap it. If Android asks, allow installs from your browser or Files app.
3. Updates install over the top and keep your data once every build is signed with the same key, which needs the signing secrets in step 1 of [Google Drive sync setup](#google-drive-sync-setup-one-time). Until they are set, CI signs each build with a new temporary key, so an update has to be installed by backing up, uninstalling and restoring.

**Web version**: once GitHub Pages is turned on (see [Web version](#web-version-github-pages)), the app runs at `https://akashbhabarwork-hue.github.io/ai-ml-roadmap-tracker/`. In Chrome or Edge you can install it as an app (Profile → Install as an app); it opens offline after the first visit.

## Features

### New web look and a real code editor (2.4)

- **Web version**: dark by default (switch to Light or System in Profile → Appearance), with bolder headings, pill buttons and cards with thin borders. On a computer there's a full-height sidebar with search (Ctrl/Cmd+K) and your streak and progress, and Home becomes a dashboard: four stat tiles that count up when the page opens, today's work on the left and the daily quiz, track and shortcuts on the right. The Android app keeps its own look.
- **Code lab editor** (web and Android): CodeMirror 6 with syntax colours, line numbers, auto-indent, bracket matching and auto-closing, code folding, Tab and Shift+Tab, Ctrl/Cmd+Enter (or Shift+Enter) to run, Ctrl/Cmd+/ to comment a line, Ctrl/Cmd+F to find, and suggestions as you type (Ctrl+Space to ask for them) for Python keywords, built-ins and common numpy, pandas and matplotlib calls, and for JavaScript. On a phone, a row of symbol keys sits under the editor. The editor is part of the app, so it works offline.

### Your materials, Code lab, search and the web version (2.3)

- **Your materials**: every roadmap day and every lesson has a **Your materials** card. Add a link (YouTube, an article, a course page, a PDF on the web), a file from your device (videos, audio, PDFs, slides, images, text, code; several at once, up to 1 GB each) or a note. Learn → **Your materials** lists everything by topic, with filters by kind.
- **Viewer with bookmarks**: YouTube videos play inside the app (privacy-enhanced mode, with an Open on YouTube fallback), and so do your own videos and audio. Add bookmarks at the current moment or at a typed time like `12:34`, tap one to jump back, and keep notes next to the video. PDFs open in the page on the web (on Android, in your PDF app); images, text and code files show inline. Code files open in the Code lab.
- **Code lab** (the new Code tab): Python (with numpy, pandas, scikit-learn, matplotlib and scipy) and JavaScript run on the device; nothing is sent to a server. Charts from matplotlib show under the output. Input for `input()` goes in the Input box. Ctrl/Cmd+Enter runs, Stop ends a long run. Every worked solution has **Run in Code lab** (your edits are kept, and the menu can put the original back), and every lesson and roadmap day has a practice pad. Python downloads about 10 MB the first time; PyTorch and TensorFlow can't run in a browser.
- **Search** (the magnifier at the top, or Ctrl/Cmd+K or `/` on a keyboard): roadmap days, lessons, solutions, notes, your materials, your code and projects.
- **Sync and backup**: materials and Code lab snippets sync through the same Google Drive folder. Files over 200 MB stay on the device where you added them. Backup files are now format 4 and include materials and snippets; files over 20 MB are listed but left out to keep the backup small (Drive sync carries them). Older backups still restore, and an older app version keeps syncing without dropping the new data.
- **On a computer**: the tab bar becomes a sidebar, the Code lab shows the editor and output side by side, and the Ask AI chat opens as a side panel.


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

### Handwritten notes and Drive sync (2.1)

- **Handwritten notes**: add pages from the camera, the gallery (several at once) or a finger/stylus sketch pad. Attach them to a lesson's Practice step or a roadmap day, or keep them as loose pages. Library → Handwritten notes shows them all. Tap a page for a full-screen view with pinch to zoom, double-tap, swipe between pages, rotate, rename, relink and delete. Photos are shrunk to at most 2200 px on the long side.
- **Backup file** (Settings → Backup file): format 3 now includes handwritten pages. Older backup files (format 1 and 2) still restore; a damaged file is rejected before anything on the phone is touched.
- **Google Drive sync** (Settings → Google Drive sync): sign in with Google once. The app keeps a **Roadmap Tracker** folder in your Drive with `roadmap-data.json` plus one file per handwritten page and recording. It syncs when the app opens, about 15 seconds after a change, when you come back to the app, when you leave it with changes not yet sent, and with **Sync now**. Each item keeps its newest change; deletions sync too. If the same note was edited on two phones between syncs, both versions are kept ("conflict copy"). The first time you connect a phone to a folder that already has data, Drive's copy wins for anything both have. Reminders, AI provider settings and API keys stay on each phone. The app uses the `drive.file` permission, so it can see only the files it created.

### Built-in study plan, worked solutions and Ask AI (2.2)

- **12-week Python and AI/ML interview plan, built in**: it appears under Learn on first launch with no import, and Home tracks it by date from Mon 14 Dec 2026 ("Today", "Catch up" or "Up next"). If you imported the same plan by hand earlier, that copy is upgraded in place and keeps your progress. If you delete it, it stays deleted; Learn → **Add the built-in 12-week Python and AI/ML interview plan** brings it back. When a new app version ships an updated plan, your copy is upgraded and keeps progress, notes, AI explanations and any extra quiz questions or flashcards.
- **Worked solutions**: each lesson's Practice step has **Show solution** panels: 60 ML solutions (runnable Python with settings as variables at the top, the approach, and the exact expected output) and 143 DSA solutions (approach, complexity, a Python solution with tests, and a link to the problem). Each code block has a Copy button.
- **Ask AI**: once an API key is set (Settings → AI assistant), a floating **Ask AI** button opens a chat. On a lesson, topic, week or plan page it sends that page as context and shows "About: …"; elsewhere it answers general questions. The key and the chat stay on the phone and go only to the provider you chose. The button hides in focus mode and while the keyboard is open, and Android's back button closes the chat.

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
- **Backup file**: Settings → Save a backup file writes one JSON file (including audio and handwritten pages) and opens the share sheet. Choose **Drive** or any app. To restore on a new phone, use Settings → Restore and pick the file.

## Google Drive sync setup (one time)

Google only lets an Android app sign in when its OAuth client matches the app's package name and signing certificate. No client ID is stored in the code.

1. **Use one signing key for every build.** If the `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS` and `KEY_PASSWORD` Actions secrets are not set, CI signs with a throwaway debug key whose fingerprint changes on every run, so Google never recognises the app and sign-in closes right after you pick your account. To make a key, run this once on your own computer (needs a JDK):
   ```
   bash scripts/make-signing-key.sh
   ```
   It creates `release.jks`, writes `release.jks.b64` (paste its contents into the `KEYSTORE_BASE64` secret) and prints the other three secret values and the SHA-1. Both files are git-ignored. Keep `release.jks` and its password somewhere safe; losing them means users must reinstall.
2. **Get the SHA-1 fingerprint**: the script prints it. After a signed build you can also read it in the workflow run's summary, or in the app under Settings → Google Drive sync → Google Cloud setup details (with a Copy button).
3. In [Google Cloud Console](https://console.cloud.google.com/): create a project, then **APIs & Services → Library → Google Drive API → Enable**.
4. **OAuth consent screen** (Google Auth Platform → Branding/Audience): app name, your email, user type External. Add the scope `.../auth/drive.file`. While the app is in Testing, add your Google account under Test users, or publish the app (`drive.file` is not a sensitive scope, so no Google review is needed).
5. **Clients → Create client → Android**: package `com.akash.roadmaptracker` and the SHA-1 from step 2.
6. Install the new APK. **If your phone has a build signed with a different key, Android won't install over it**: first save a backup file (Settings → Backup file), uninstall, install the new APK, then restore the file. After that, updates install over the top.
7. Settings → Google Drive sync → Connect Google Drive.

**Troubleshooting**
- **Nothing happens after you pick your account** (the sign-in sheet closes and Drive stays disconnected): Google didn't recognise the app. The settings card now shows the reason. Check that the build is signed with your permanent key (the card warns when it isn't), that the Android client's package and SHA-1 match the values on the card, that the Drive API is enabled, and that your account is a test user.
- **"Google Drive isn't set up for this build of the app yet"**: the package name or SHA-1 in step 5 doesn't match the installed APK.

## Web version (GitHub Pages)

`.github/workflows/deploy-web.yml` builds the same app and publishes `www/` to GitHub Pages on every push to `main`.

1. Repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. Run the workflow once (Actions → Deploy web version → Run workflow), or push to `main`.
3. Open `https://akashbhabarwork-hue.github.io/ai-ml-roadmap-tracker/`.

Data in the web version lives in that browser (IndexedDB). Use Google Drive sync or a backup file to move it between the phone and the browser.

**Google Drive sync on the web** needs a second OAuth client, because the Android client only works in the APK:

1. In the same Google Cloud project: **Clients → Create client → Web application**.
2. Under **Authorized JavaScript origins** add `https://akashbhabarwork-hue.github.io` (no path, no trailing slash). Add `http://localhost:8080` too if you test locally.
3. Copy the client ID. Either set it for the whole site as the repository **variable** `GOOGLE_WEB_CLIENT_ID` (Settings → Secrets and variables → Actions → Variables) and run the workflow again, or paste it in the web app under Profile → Google Drive sync → Google Cloud setup details. A client ID isn't a secret.
4. The Drive API, consent screen and test users are the ones from the Android setup above.
5. Profile → Google Drive sync → Connect Google Drive. In a browser, Google asks you to sign in again after about an hour; **Sync now** does that.

**Vercel** works too: import the repo, set the build command to `npm run build`, the output directory to `www`, and add the Vercel domain to the web client's authorized origins.

To try it locally: `npm run build`, then `npx serve www -l 8080` and open `http://localhost:8080`.

## Build

Pushing to `main` runs `.github/workflows/build-apk.yml`, which builds the web app (`src/` → `www/app.js` with esbuild), syncs it into the Capacitor Android project, builds a signed release APK and publishes it as a GitHub release. Pull requests run the same build and upload the APK as a workflow artifact, without publishing a release.

Local build (needs Node 22, JDK 21, Android SDK):

```
npm ci
npm run sync
cd android && ./gradlew assembleDebug
```

Roadmap content lives in `src/roadmap.json`.

The built-in study plan is generated, not edited by hand:
- Source: `scripts/plan/ai-ml-12-week-plan.json` (lesson text) and `scripts/plan/solutions/` (one Python file per solution: `ml/m{week}l{day}.py` and `dsa/<leetcode-slug>.py`). A solution file's docstring holds its title, `Approach:`, optional `Complexity:` and `Expected output:`; the rest of the file is the code shown in the app.
- `npm run plan` rebuilds `www/plans/ai-ml-12-week.json` and fails if any solution would be dropped. Raise `version` in `scripts/plan/build-plan.mjs` when you change content, so phones upgrade their copy.
- `npm run verify-solutions` (Python 3 with numpy, pandas, scikit-learn, scipy, statsmodels, torch, onnx, onnxruntime, lightgbm, faiss-cpu, fastapi, httpx, python-multipart, rank_bm25, shap, matplotlib, pytest and hypothesis) runs every DSA file (its tests must pass) and every ML file (its output must match `Expected output`). Four ML files need things a CI machine doesn't have (MLflow, Ultralytics with your plate model, a Hugging Face download, a traffic video) and are only compiled: `m4l2`, `m7l1`, `m8l1` and `m11l4`. A few ML solutions use stand-ins because those resources aren't available offline (for example synthetic data in place of CIFAR-10 or your own images); each one says so in its approach.

Tests (backup/restore round trips, the Drive merge rules, the built-in plan and its solutions, plan upgrades and the chat message handling; no device needed): `npm test`.
