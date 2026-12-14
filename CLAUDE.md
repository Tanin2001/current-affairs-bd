# Claude instructions — Current Affairs BD

This repository contains the user's existing Current Affairs BD website. Do not rebuild it, replace its design, or create another app.

## Required working method
- Read `AI_UPDATE_GUIDE_BN.md` first.
- The only shared content store is `data/store.json`.
- For a news update, edit `data/store.json` only. Preserve the schema, other dates and historical entries.
- For a code change, modify the original exported application and keep `index.html` and `কারেন্ট অ্যাফেয়ার্স – Current Affairs.html` identical.
- Never add a paid AI API, Claude Artifact runtime, secrets, tokens or passwords to the public repository.
- Run `node scripts/validate-store.mjs` before committing data.
- Cite real sources inside the data. Distinguish event date and publication date. Do not invent names, URLs, figures, official titles, or quotes.

## To make changes in GitHub
The normal Claude GitHub connector used with “Add from GitHub” is documented for reading repository content into a chat/project. For directly committing/pushing changes, use Claude Code on the web or another Claude Code session that has GitHub push access. Connect GitHub, authorize the `Tanin2001/current-affairs-bd` repository, and make the change on `main` or propose a pull request.

If the current Claude plan/session does not provide a GitHub write-capable workflow, do not claim the update is published. Return the complete validated JSON patch for the user or ask ChatGPT to commit it. Do not request or store a personal access token in website code.
