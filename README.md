# Current Affairs BD

The original bilingual Current Affairs app is preserved in its existing HTML design and features.

## Website files
- `index.html` — website entry point (same app as the original exported HTML).
- `কারেন্ট অ্যাফেয়ার্স – Current Affairs.html` — retained original filename.
- `data/store.json` — shared content store.

## Shared updates with ChatGPT and Claude
Both assistants should update **the same** `data/store.json` file in this repository. Keep this data model:

- `editions`: daily editions; each record uses the app's original format and must have a `date` field, `sections`, and `mcqs`.
- `months`: monthly editions, same record format.
- `years`: yearly editions, same record format.
- `digest`: newspaper digests; each record has a `date`.
- `prep`: job-preparation sets; each record has an `id`.
- `jobs`: an array of job collection documents, normally `{ "id": "main", "items": [...], "checked": "YYYY-MM-DD" }`. Use a stable `id` so the full job list can be replaced cleanly.

Update `updatedAt` whenever the shared file changes. Do not invent source URLs or facts. Verify current affairs against reliable, dated sources before publishing.

The Admin backup/import function saves imported records to the current browser only. To make data shared across devices and both assistants, update and commit `data/store.json` in GitHub.

## Hosting limitation
This repository is currently private. GitHub Pages on GitHub Free requires a public repository; GitHub Pages sites are publicly accessible. Do not change repository visibility without the owner's explicit approval. See [GitHub Pages requirements](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site).
