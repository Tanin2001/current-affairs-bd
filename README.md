# Current Affairs BD

A free, independent GitHub Pages website based on the original Claude-exported HTML. The original design, navigation and study features are retained; the app no longer requires Claude's artifact runtime.

## Live website
https://tanin2001.github.io/current-affairs-bd/

## Files
- `index.html`: hosted website entry point.
- `কারেন্ট অ্যাফেয়ার্স – Current Affairs.html`: retained original export, kept in sync.
- `data/store.json`: shared news, quiz, digest, job-prep and job circular data.
- `manifest.webmanifest`, `sw.js`, `icon.svg`: installable PWA manifest, offline shell and app icon.
- `AI_UPDATE_GUIDE_BN.md`: detailed publishing instructions for ChatGPT and Claude.
- `scripts/live_collector.py`: free RSS headline and official Teletalk job collector.
- `.github/workflows/live-updates.yml`: scheduled collector workflow (every 30 minutes).

## Shared updates
ChatGPT and Claude must both edit the same `data/store.json` file in this repository. The website reads that file at startup, on the refresh button, and every 30 minutes. A GitHub Actions collector runs at :07 and :37 each hour, reads publisher RSS feeds and the official Teletalk live-jobs list, and commits new items. Refresh reloads the newest published snapshot; it cannot fetch breaking news directly from publishers on every tap. GitHub scheduled runs can be delayed or occasionally skipped under load. The collector uses no paid API or Claude runtime. RSS headlines are retained in their publisher's original language; an automatic verified translation service is not included.

Read `AI_UPDATE_GUIDE_BN.md` before preparing an edition. Preserve the existing JSON arrays, verify sources, and commit updates to `main`.

## Browser backup
The Admin panel exports and imports a JSON backup. An import is stored locally in that browser/device; it does not automatically commit to GitHub. For updates visible to everyone, update `data/store.json` in the repository.

## Privacy
This repository is public because GitHub Free Pages sites are public. Do not put passwords, API keys, personal data, or private notes in repository files.


## Validation
Every change to `data/store.json` is checked by GitHub Actions using `.github/workflows/validate-content.yml` and `scripts/validate-store.mjs`.

## Old Claude Artifact data
The HTML export does not include the original Claude Artifact database. See `DATA_RESTORE_GUIDE_BN.md` for the one-time migration steps.


## Historical archive coverage
The 2026 monthly and yearly archives were reconstructed from public parliamentary press-clipping archives and cited primary/reputable reporting. Daily entries are key-date snapshots, not a complete reconstruction of the private Claude Artifact database, which was not part of the exported HTML. The current Daily, Newspaper Digest and BCS/Job Preparation banks contain a 90-question bilingual 2026 revision set. Individual monthly archives include only month-specific verified highlights.
