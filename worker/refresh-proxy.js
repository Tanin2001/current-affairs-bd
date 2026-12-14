/**
 * Current Affairs BD — secure GitHub Actions refresh proxy
 *
 * Cloudflare Worker bindings/secrets:
 *   GITHUB_TOKEN  Secret: fine-grained PAT with Actions: Read and write
 *   REPO_OWNER    Variable: Tanin2001
 *   REPO_NAME     Variable: current-affairs-bd
 *   ALLOWED_ORIGIN Variable: https://tanin2001.github.io
 *   REFRESH_KV    KV namespace binding (create namespace named REFRESH_KV)
 *
 * Deploy this file as the Worker entry point. Never put GITHUB_TOKEN in the website.
 */
const corsHeaders = (origin) => ({
  "Access-Control-Allow-Origin": origin,
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Vary": "Origin",
});

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const allowed = env.ALLOWED_ORIGIN || "https://tanin2001.github.io";
    if (origin !== allowed) return new Response("Forbidden", { status: 403 });

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    if (request.method !== "POST") {
      return new Response("Method not allowed", { status: 405, headers: corsHeaders(origin) });
    }
    if (!env.GITHUB_TOKEN || !env.REFRESH_KV || !env.REPO_OWNER || !env.REPO_NAME) {
      return new Response(JSON.stringify({ ok: false, error: "Worker setup is incomplete." }), {
        status: 503, headers: { ...corsHeaders(origin), "Content-Type": "application/json" }
      });
    }

    const key = "last-refresh";
    const last = await env.REFRESH_KV.get(key);
    if (last && Date.now() - Number(last) < 5 * 60 * 1000) {
      return new Response(JSON.stringify({ ok: false, error: "Please wait before starting another collection." }), {
        status: 429, headers: { ...corsHeaders(origin), "Content-Type": "application/json" }
      });
    }

    const api = `https://api.github.com/repos/${env.REPO_OWNER}/${env.REPO_NAME}/actions/workflows/live-updates.yml/dispatches`;
    const gh = await fetch(api, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
        "User-Agent": "Current-Affairs-BD-Refresh"
      },
      body: JSON.stringify({ ref: "main" })
    });

    if (gh.status !== 204) {
      const detail = (await gh.text()).slice(0, 500);
      return new Response(JSON.stringify({ ok: false, error: "GitHub did not accept the workflow request.", detail }), {
        status: 502, headers: { ...corsHeaders(origin), "Content-Type": "application/json" }
      });
    }

    await env.REFRESH_KV.put(key, String(Date.now()), { expirationTtl: 600 });
    return new Response(JSON.stringify({ ok: true, message: "Collector started." }), {
      status: 200, headers: { ...corsHeaders(origin), "Content-Type": "application/json" }
    });
  }
};
