# Secure refresh trigger (one-time setup)

The website is a static GitHub Pages site. It cannot safely call GitHub Actions directly because that would expose a GitHub token to every visitor. This Cloudflare Worker keeps the token server-side.

## 1. Create a Cloudflare Worker
1. Sign in to Cloudflare and open **Workers & Pages**.
2. Create a Worker named `current-affairs-refresh`.
3. Replace its starter code with `refresh-proxy.js` from this folder and deploy.

## 2. Create a KV namespace
1. In Workers & Pages → KV, create a namespace named `CURRENT_AFFAIRS_REFRESH`.
2. Open the Worker → Settings → Bindings → Add → KV Namespace.
3. Set the variable name to `REFRESH_KV` and select that namespace.

## 3. Add Worker variables and secret
Add these Worker settings:
- Variable `REPO_OWNER`: `Tanin2001`
- Variable `REPO_NAME`: `current-affairs-bd`
- Variable `ALLOWED_ORIGIN`: `https://tanin2001.github.io`
- Secret `GITHUB_TOKEN`: a fine-grained GitHub Personal Access Token limited to this repository, with **Actions: Read and write** permission.

Never paste the token into the website, a public file, or a chat. If the repository URL or GitHub Pages origin differs, adjust `ALLOWED_ORIGIN`.

## 4. Connect the Worker URL to the website
After deployment, copy the Worker URL (for example, `https://current-affairs-refresh.<your-subdomain>.workers.dev`). The website needs this public URL configured as its refresh endpoint. The URL is not a secret; the GitHub token remains only in the Worker secret store.

## Protection and limits
- Only the configured website Origin is accepted by browser requests.
- Requests are throttled to one accepted collection request per five minutes.
- GitHub Actions still controls collection and publishing; the website waits for the new published snapshot.
- Cloudflare and GitHub may apply their own free-plan quotas or availability limits.
