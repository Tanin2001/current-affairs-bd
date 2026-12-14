# Google Apps Script scheduler (15-minute trigger)

This is an optional scheduler for the existing GitHub Actions collector. It does **not** collect or rewrite news itself. It asks GitHub to run the existing `live-updates.yml` workflow, which then runs `scripts/live_collector.py` and publishes `data/store.json`.

## One-time setup

1. Open [Google Apps Script](https://script.google.com/) and create a **New project**.
2. Replace the editor contents with the complete code from [Code.gs](./Code.gs).
3. In the GitHub repository, create a fine-grained personal access token for **only** `Tanin2001/current-affairs-bd`. Give it **Actions: Read and write** permission. No Contents permission is needed for dispatching the workflow. Copy the token once.
   - GitHub token settings: https://github.com/settings/personal-access-tokens
   - Never paste the token into this repository, a website page, or a chat.
4. In Apps Script, open **Project Settings** (gear icon) → **Script properties** → **Add script property**:
   - Property: `GITHUB_TOKEN`
   - Value: paste the token
   Save.
5. Return to the editor, select `install15MinuteTrigger`, and press **Run**. Approve Google's authorization prompts.
6. Open **Executions** in Apps Script. The first run should finish successfully. You can also run `schedulerStatus` to check that a trigger exists and a dispatch timestamp is recorded.

## What happens after setup

- Google Apps Script attempts to dispatch the GitHub collector every 15 minutes.
- GitHub runs the existing workflow and publishes updated data if anything changed.
- The website continues loading the published JSON as before.

## Important limitations

- Google time-driven triggers are approximate, not guaranteed to fire at an exact minute.
- GitHub Actions may queue or delay workflow runs.
- This trigger only starts the existing collector. It does not add AI-written analysis, translate RSS content, or guarantee that every publisher has new stories.
- If the GitHub token is revoked or expires, dispatching stops until the Script Property is updated.
- Keep the token only in Apps Script Script Properties. Do not commit it to GitHub or expose it in browser JavaScript.

## Existing GitHub schedule

The repository's native GitHub cron remains in place as a fallback. If both schedulers run, occasional duplicate collection runs are possible; the workflow's concurrency group prevents simultaneous runs but cannot eliminate every sequential duplicate.
