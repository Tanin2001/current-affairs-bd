# Current Affairs BD — One-Click Update backend

The website's ⚡ button calls this Cloudflare Worker. The Worker securely dispatches the existing GitHub Actions workflow; it never exposes the GitHub token to visitors.

## Deployed Worker
- Worker name: `current-affairs-one-click`
- Endpoint: `https://current-affairs-one-click.current-affairs-bd-tanin.workers.dev`
- Health check: `GET /health`
- Update trigger: `POST /update`

## One-time secret setup (required)
1. Open Cloudflare Dashboard → Workers & Pages → `current-affairs-one-click` → Settings → Variables and Secrets.
2. Add a **Secret** named `GITHUB_TOKEN`.
3. Use a GitHub fine-grained personal access token restricted to repository `Tanin2001/current-affairs-bd`, with **Actions: Read and write** and **Metadata: Read-only** permissions.
4. Save and redeploy the Worker if Cloudflare asks.

Do not paste this token into the website, repository, or chat. The website button will show a setup message until the secret exists.

## What happens after setup
1. Visitor taps ⚡ once.
2. Worker calls GitHub's workflow-dispatch API for `.github/workflows/live-updates.yml`.
3. Existing collector gathers RSS and official Teletalk job data and publishes `data/store.json`.
4. Website checks for the new published snapshot and reloads it.

A queued response means GitHub accepted the run; it does not guarantee that every source is reachable or that new stories exist. The current collector is not ChatGPT itself and does not generate AI-written editorial content. API-based AI research can be added separately if desired.

## Security note
The Worker accepts browser requests only from `https://tanin2001.github.io`. This Origin check is a browser safeguard, not a complete authentication system; before public high-traffic use, add Cloudflare Turnstile or rate limiting. Keep the GitHub token private.
