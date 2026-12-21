# Current Affairs BD

A free, independent GitHub Pages website based on the original exported HTML. The site keeps its study features and does not require an AI API key or paid content API.

## Live website

https://tanin2001.github.io/current-affairs-bd/

## Main files

- `index.html`: website interface, ordinary snapshot reload and the ⚡ priority-update button.
- `data/current_affairs.json`: curated, source-checked bilingual affairs and linked MCQs.
- `data/current_affairs_watch.json`: fresh publisher leads awaiting independent editorial verification.
- `data/store.json`: published job circulars and the shared website data.
- `data/priority_status.json`: lightweight status file polled by the ⚡ button.
- `scripts/current_affairs_watch.py`: RSS/source-watch collector and exam-relevance filter.
- `scripts/priority_refresh.py`: priority-only Current Affairs and job refresh.
- `scripts/live_collector.py`: Alljobs by Teletalk and JagoJobs job collection.
- `scripts/job_source_probe.py`: source reachability and robots-policy checks.
- `.github/workflows/live-updates.yml`: priority collector, scheduled every two hours (Asia/Dhaka), plus push and manual triggers.
- `.github/workflows/archive-updates.yml`: separate historical archive refresh.
- `.github/workflows/live-updates-backup.yml`: manual fallback collector.

## How updates work

1. **Scheduled priority refresh:** GitHub Actions runs the Current Affairs source-watch and Government/Private Job collectors every two hours in the Asia/Dhaka timezone. GitHub may delay a scheduled run, so this is an approximate schedule rather than an exact-minute guarantee.
2. **⚡ one-click update:** the button asks the Cloudflare Worker `current-affairs-one-click` to dispatch `live-updates.yml` with `priority_only=true`. It prioritises Current Affairs source leads and job circulars, validates the published data, and writes a status update to `data/priority_status.json`. The page polls that status and reloads the latest published data when the run completes.
3. **What priority mode skips:** it intentionally does not refresh Home RSS headlines, newspaper digests or historical archive roll-ups. Home RSS collection is a separate background/manual path; the archive has its own workflow. The ordinary ↻ button only reloads the latest snapshot and does not start a collector.
4. **Current Affairs has two layers:** `data/current_affairs.json` contains fully curated bilingual explanations and linked MCQs. `data/current_affairs_watch.json` contains recent publisher leads shown separately with an unverified-source warning. The automated source-watch does not invent full explanations or MCQs and never promotes a lead into the curated list by itself.
5. **Jobs:** Government vacancies are collected from the public Alljobs by Teletalk API, with official source links. Private vacancies are collected from Alljobs when supplied and from JagoJobs public listings when a current employer post can be verified. Some JagoJobs posts do not state an application deadline; those cards explicitly say so and link to the original listing. Applicants must verify the employer's original circular before applying.
6. **Other job portals:** Bdjobs is kept as a discovery link because its robots policy disallows general crawling. Other portals remain discovery links until a permitted, reliable feed/API or parser is verified. The collector does not fabricate vacancy titles or deadlines.
7. **Page polling:** the website reloads published data at startup, every five minutes while open, and when the tab becomes visible again. The five-minute page check does not run a collector; it only looks for data already published by GitHub Actions.
8. **Worker security:** the Cloudflare Worker keeps the private `GITHUB_TOKEN` in Worker Secrets. The token is never exposed in `index.html` or browser code. The Worker checks that the secret is configured, applies a short cooldown and dispatches the priority-only workflow.

## Reliability and limits

- The priority workflow validates JSON and curated affairs, runs offline collector regression tests, checks the protected Worker health endpoint and retries safe publication after refreshing from the latest `main` branch.
- Priority runs replace older priority runs so a stale run cannot block a newer refresh. Archive and manual-backup runs queue behind priority updates.
- Collector status reports source-check time and feed success counts. Some publisher feeds may be unavailable, delayed, incomplete or change format.
- RSS headlines stay in their publisher's original language; automatic translations are not treated as verified.
- The static site and GitHub Actions are controlled by GitHub, so exact deployment and schedule timing cannot be guaranteed.
- The site is free to host but the repository is public. Never put passwords, API keys, personal data or private notes in repository files.

## Shared updates with ChatGPT and Claude

Both assistants should update the same repository while preserving the existing data schema. Read `AI_UPDATE_GUIDE_BN.md` before preparing a researched edition. The ChatGPT research handoff opens a prefilled task in the user's own ChatGPT session; it requires the user to be signed in and approve the work. The website does not run ChatGPT unattended and does not need an OpenAI API key.

## Browser backup

The Admin panel exports and imports JSON backups. An import is stored only in that browser/device; it does not automatically update GitHub. To publish shared updates, commit the updated data file to `main`.

## Historical archive coverage

The 2026 monthly and yearly archives were reconstructed from public parliamentary press-clipping archives and cited reporting. Daily entries are key-date snapshots, not a complete reconstruction of the private Claude Artifact database. Monthly archives contain a phone-friendly selection of linked clippings, not every full-text newspaper article.
