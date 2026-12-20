# Current Affairs BD

A free, independent GitHub Pages website based on the original Claude-exported HTML. The original design, navigation and study features are retained; the app does not require Claude's artifact runtime.

## Live website
https://tanin2001.github.io/current-affairs-bd/

## Main files
- `index.html`: website interface and Refresh button.
- `data/store.json`: shared news, daily editions, newspaper digest, quizzes, job preparation and job circulars.
- `scripts/live_collector.py`: free RSS headline and official Teletalk job-list collector.
- `.github/workflows/live-updates.yml`: primary scheduled collector (four times per hour, every 15 minutes).
- `.github/workflows/live-updates-backup.yml`: manual fallback collector; it has no schedule, so it cannot duplicate the primary schedule.
- `.github/workflows/validate-content.yml` and `scripts/validate-store.mjs`: data and app validation.
- `sw.js`, `manifest.webmanifest`, `icon.svg`: installable PWA and offline support.

## How updates work
1. GitHub Actions runs a background collector on the primary 15-minute UTC schedule. GitHub may delay or skip scheduled jobs, so the schedule is approximate rather than an exact guarantee.
2. The ⚡ one-click button is a separate **priority-only** path. It asks the Cloudflare Worker `current-affairs-one-click` to dispatch `live-updates.yml` with `priority_only=true`. That path refreshes the Current Affairs publisher-source watch and Government/Private Job records first. It skips general Home RSS headlines, digest editions and archive roll-ups. The GitHub Actions concurrency group for this path is separate from the background collector, so a running Home/news update does not hold up the priority job.
3. Current Affairs has two layers: `data/current_affairs.json` contains fully curated bilingual affairs and linked MCQs; `data/current_affairs_watch.json` contains fresh publisher leads displayed in the Current Affairs section with a clear **unverified source lead** label. The automated collector does not invent full explanations or MCQs. A lead becomes a curated affair only after independent source checking and editorial review.
4. Government jobs are collected from the public Alljobs by Teletalk API, with the legacy official Teletalk live-jobs index as fallback. Private posts are collected from Alljobs when its API supplies them and from a small JagoJobs public-listing parser when the latest robots check permits it and a source-reported deadline can be read. Other portals (including Bdjobs, whose robots policy disallows this collector) remain discovery links until a permitted feed/API is confirmed. The collector stores only the job title, employer, dates, source and original listing link; applicants should confirm details on the employer's original circular.
5. The ↻ Refresh button reloads the latest published snapshot already available on GitHub Pages. It does not launch a collector. The website also reloads data at startup, every five minutes while open, and when the tab becomes visible again.
6. The Worker keeps the private `GITHUB_TOKEN` as a secret; the token is never exposed in `index.html` or the browser. The Worker checks its secret, applies a short cooldown and dispatches the priority-only workflow.
## Reliability and limits
- Collectors retry transient feed failures and preserve still-valid previously published job records when a source is unavailable or cannot be parsed. Bdjobs robots.txt disallows general crawlers, so automated Bdjobs scraping is disabled. Probdjobs terms prohibit automated bots and bulk scraping without written permission. Official BPSC, Bangladesh Bank, DPE, NTRCA and related portals are currently monitored for reachability, not yet parsed into vacancy records. DhakaCareers is retained as a source-register/manual discovery candidate unless a repeatable public listing parser can be verified.
- Collector status reports feed success counts and the last check time. Some publisher feeds may be unavailable, delayed, incomplete or change format.
- RSS headlines are kept in their original language. The collector does not provide verified automatic translation or AI-written analysis.
- GitHub Actions scheduling and GitHub Pages deployment are controlled by GitHub and cannot be guaranteed to run at an exact minute.
- The site is static and free to host. One-tap collection is handled by the separate Cloudflare Worker; keep its GitHub credential in Worker Secrets and never place a personal access token in `index.html`.

## Shared updates with ChatGPT and Claude
Both assistants should update the same `data/store.json` file, preserving its schema and existing records. Read `AI_UPDATE_GUIDE_BN.md` before preparing a researched edition. Claude's standard GitHub connector may read repository files; direct commits require Claude Code with GitHub write access. ChatGPT's GitHub permission does not grant Claude access.

## Browser backup
The Admin panel exports and imports JSON backups. An import is stored only in that browser/device; it does not automatically update GitHub. To publish shared updates, commit the updated `data/store.json` file to `main`.

## Privacy
This repository is public because GitHub Free Pages sites are public. Never put passwords, API keys, personal data or private notes in repository files.

## Historical archive coverage
The 2026 monthly and yearly archives were reconstructed from public parliamentary press-clipping archives and cited reporting. Daily entries are key-date snapshots, not a complete reconstruction of the private Claude Artifact database. Monthly archives contain a phone-friendly selection of linked clippings, not every full-text newspaper article.
