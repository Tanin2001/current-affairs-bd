# ChatGPT + Claude: shared update instructions

**Live website:** https://tanin2001.github.io/current-affairs-bd/  
**Repository:** https://github.com/Tanin2001/current-affairs-bd  
**Only shared content file:** `data/store.json`

Both assistants should update this same file. Do not create a second website, do not redesign the app, and do not add paid APIs, Claude runtime dependencies, tokens, or secrets.

## Publishing steps for either assistant
1. Read the current `data/store.json` from the repository first.
2. Search current sources. Compare the date an event happened with the date the source published the report.
3. Write or update the correct daily/monthly/yearly edition using the app schema below.
4. Preserve all other dates and existing arrays. Do not replace the file with only the current edition.
5. Validate the JSON and check links before committing to the `main` branch.
6. Update `updatedAt` in ISO-8601 UTC format.
7. Tell the owner which date was updated and list the source outlets used.

## Daily/monthly/yearly edition schema
```json
{
  "date": "YYYY-MM-DD",
  "source": "researched",
  "updatedAt": "2026-12-14T06:00:00.000Z",
  "title_en": "Daily Current Affairs — 14 December 2026",
  "title_bn": "দৈনিক কারেন্ট অ্যাফেয়ার্স — ১৪ ডিসেম্বর ২০২৬",
  "top": [
    {"en": "Top headline", "bn": "শীর্ষ শিরোনাম"}
  ],
  "sections": [
    {
      "cat": "bd",
      "title_en": "Bangladesh",
      "title_bn": "বাংলাদেশ",
      "items": [
        {
          "src": "BSS",
          "url": "https://example.com/article",
          "en": "Factual English summary.",
          "bn": "তথ্যভিত্তিক বাংলা সারাংশ।",
          "d_en": "Background and significance.",
          "d_bn": "পটভূমি ও গুরুত্ব।"
        }
      ]
    }
  ],
  "mcqs": [
    {
      "q_en": "Question?",
      "q_bn": "প্রশ্ন?",
      "opts_en": ["A", "B", "C", "D"],
      "opts_bn": ["ক", "খ", "গ", "ঘ"],
      "ans": 0,
      "exp_en": "Why this is correct.",
      "exp_bn": "কেন এটি সঠিক তার ব্যাখ্যা।",
      "src": "BSS",
      "date": "YYYY-MM-DD",
      "url": "https://example.com/article",
      "cat": "bd"
    }
  ]
}
```

Valid category keys: `bd`, `pol`, `eco`, `intl`, `sci`, `sport`, `env`, `days`, `awd`, `edu`, `law`, `hlt`, `frn`, `def`.

## Other content collections
- `digest`: newspaper digest objects with `date`, `topics`, and `mcqs`. Each topic supports `cat`, `title_en`, `title_bn`, `sum_bn`, `src`, `url`, and `date`.
- `prep`: job-preparation objects, each with a stable `id` and `mcqs`.
- `jobs`: array of job groups, each with a stable `id`, `checked` date, and `items`. A job item uses `id`, `org_bn`, `org_en`, `cat`, `start`, `end`, `vac`, `note`, `link`, and `added`.


## Curated Current Affairs section
- The top-level **Current Affairs** tab reads `data/current_affairs.json`; it is separate from the RSS-based daily news editions in `data/store.json`.
- Keep exactly two sections in the interface: Bangladesh Affairs (`বাংলাদেশ বিষয়াবলি`) and International Affairs (`আন্তর্জাতিক বিষয়াবলি`). The year filter is derived from each record's `date` field.
- Each entry must have a reliable original source, event date, concise Bangla explanation, exam relevance, key facts and at least one bilingual MCQ. MCQs are intentionally not displayed inside the Current Affairs list; the site collects them in Quiz Center under Current Affairs MCQs.
- The 15-minute RSS/Teletalk collector does **not** create or verify curated Current Affairs entries or generate their MCQs. Those records must be researched, source-checked and committed to `data/current_affairs.json`. Do not label RSS headlines as verified affairs.
- The historical 2025 and 2026 monthly/yearly clipping archives are separate reference collections, not complete full-text newspaper archives. The collector selects up to 30 linked headlines per month from the public Bangladesh Parliament Library e-Clipping service.

## Source quality
Prefer primary/official sources, BSS, UNB, Dhaka Tribune, The Daily Star, bdnews24, Reuters, AP, and official institutions. Do not invent URLs, quotes, statistics, dates, or officeholder names. Clearly label forecasts, proposals and allegations. Include both event date and publication date in the explanation when they differ.

## One-click ChatGPT research handoff

The Live News Feed and Admin page include an **Open ChatGPT research** link. It opens ChatGPT with a prefilled task for the connected GitHub repository and asks ChatGPT to use web search, inspect the current files, preserve the schema/design, verify original sources, deduplicate, validate, and commit reviewed changes. The `↻` button reloads the latest published snapshot; `⚡` dispatches the free collector workflow. The ChatGPT link is a user-session handoff, not a server-side model integration:
- The owner must be signed in to ChatGPT and send/approve the task.
- GitHub repository access must already be connected and have the required write permission.
- The handoff uses the ChatGPT web app's prefilled-query URL convention; if the app does not prefill on a device, use the Update guide and paste the task manually.
- It does not expose a GitHub token, OpenAI API key, or any secret in the public website.
- The ⚡/Refresh control remains a separate deterministic RSS + official-job workflow. It does not invoke ChatGPT.

## ChatGPT integration and verification boundary

- This repository does not call the ChatGPT model from GitHub Actions or from the public website. A real unattended model call requires an authorised model endpoint and credentials; do not claim that a scheduled RSS run is a ChatGPT/AI run.
- Under the project's no-paid-API/no-token rule, ChatGPT is used as a human-in-the-loop research and editing assistant through the connected GitHub workflow. It can research current sources, prepare bilingual explanations and MCQs, validate the existing schema, and commit reviewed changes when the repository connection permits.
- The scheduled collector is a deterministic source collector, not an AI fact-checker. RSS items are publisher-feed leads. Their source URL and publication date are retained, but `verified=false` until the original report or official document is checked. A translation is not evidence that the underlying claim is true.
- English and Bangla source stories are translated in both directions when a public no-key translation endpoint is available. The collector tries alternate Google translation endpoints and limits repeat attempts; if all are rate-limited or unavailable, preserve the publisher’s original language and mark the record `source-language-only`. Do not insert pseudo-translations such as “Original Bangla headline”.
- BBC News বাংলা (`https://feeds.bbci.co.uk/bengali/rss.xml`) is included as a native Bangla RSS source alongside the English-language feeds. Source-native Bangla/English coverage is preferred over fabricated translation; a translation is shown only when an endpoint returns text.
- Duplicate detection normalises URL host/path and removes common tracking parameters before comparing feed entries and today's existing items. It does not merge different articles merely because their headlines look similar.
- On source or translation failure, keep the original source text, mark the source/feed status, and retry on a later scheduled run. Never interpret an unavailable feed as proof that no news or vacancies exist.

## Important architecture
This is a static GitHub Pages website. News content is read from `data/store.json`. The browser's Admin backup/import stores imported records only on that device; the shared copy changes only when an assistant commits the JSON file to GitHub. The website has no background AI, paid API, or secret runtime dependency.


## Claude থেকে এই repository-তে write access
Claude-এর সাধারণ GitHub “Add from GitHub” connector repository-র file পড়ার জন্য। সরাসরি commit/push করতে Claude Code on the web বা GitHub write permission-সহ Claude Code session ব্যবহার করতে হবে। Official setup: https://code.claude.com/docs/en/claude-code-on-the-web এবং https://support.claude.com/en/articles/10167454-use-the-github-integration । Claude-এর account থেকে repository-তে access authorize করতে হবে; ChatGPT-এর connection Claude-কে automatic permission দেয় না.

## পুরোনো Claude Artifact data migration
HTML export-এ পুরোনো database records থাকে না। পুরোনো Artifact-এ bottom navigation → More → Admin → Backup & Import → Export to box ব্যবহার করে JSON export করুন (Claude-এর top-level three-dot menu নয়)। JSON ChatGPT-কে দিলে সেটি data/store.json-এ merge করা যাবে। বিস্তারিত: DATA_RESTORE_GUIDE_BN.md.
