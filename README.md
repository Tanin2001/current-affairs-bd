# Current Affairs BD

A free, independent GitHub Pages website based on the original Claude-exported HTML. The original design, navigation and study features are retained; the app does not require Claude's artifact runtime.

## Live website
https://tanin2001.github.io/current-affairs-bd/

## Main files
- `index.html`: website interface and Refresh button.
- `data/store.json`: shared news, daily editions, newspaper digest, quizzes, job preparation and job circulars.
- `scripts/live_collector.py`: free RSS headline and official Teletalk job-list collector.
- `scripts/bdjobs_collector.py`: public Bdjobs private-sector listing collector.
- `scripts/job_source_probe.py`: non-invasive availability checks for official government and private job sources; see `docs/JOB_SOURCE_REGISTER.md`.
- `.github/workflows/live-updates.yml`: primary scheduled collector (four times per hour, every 15 minutes).
- `.github/workflows/live-updates-backup.yml`: manual fallback collector; it has no schedule, so it cannot duplicate the primary schedule.
- `.github/workflows/validate-content.yml` and `scripts/validate-store.mjs`: data and app validation.
- `sw.js`, `manifest.webmanifest`, `icon.svg`: installable PWA and offline support.

## How updates work
1. GitHub Actions runs the collector on the primary workflow's 15-minute UTC schedule. GitHub may delay or skip scheduled jobs, so this is an approximate interval, not a guaranteed exact start time.
2. The collector reads public RSS feeds and the official Teletalk live-jobs page. The private-job collector reads public Bdjobs listing/detail pages where accessible, while the source probe records which official and private portals are reachable. It preserves publisher-language headlines, deduplicates article URLs, checks job circulars and writes a collector heartbeat/status to `data/store.json`.
3. The website loads the shared JSON at startup, when the Refresh button is pressed, every five minutes while open, and when the tab becomes visible again. The service worker requests fresh content and keeps an offline copy.
4. The ↻ Refresh button reloads the latest data already published to GitHub Pages; it does not start a new collection run. The ⚡ button sends an authenticated request to the Cloudflare Worker `current-affairs-one-click`, which keeps the private `GITHUB_TOKEN` as a Worker secret and dispatches the GitHub Actions collector. The token is never exposed in `index.html` or the browser. The collector updates RSS headlines, the Parliament Library clipping archive, and official Teletalk jobs; private-job collectors add only listings they can parse safely. It does **not** write or generate curated affairs/MCQs in `data/current_affairs.json`. Those must be researched, source-checked and committed separately.

## Reliability and limits
- Collectors retry transient feed failures and preserve still-valid previously published job records when a source is unavailable or cannot be parsed. Bdjobs access/parsing is checked on each run; a successful workflow does not guarantee that new private listings were found. Official BPSC, Bangladesh Bank, DPE, NTRCA and related portals are currently monitored for reachability, not yet parsed into vacancy records.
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
