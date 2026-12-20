/**
 * Current Affairs BD — Cloudflare one-click update Worker.
 * Deploy as a module Worker named current-affairs-one-click.
 * Required secret: GITHUB_TOKEN (fine-grained PAT for this repository,
 * Actions: Read and write; Metadata: Read-only).
 */
let lastAcceptedAt = 0;
export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const allowed = "https://tanin2001.github.io";
    const cors = {
      "Access-Control-Allow-Origin": allowed,
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin"
    };
    if (origin && origin !== allowed) return new Response("Forbidden", { status: 403 });
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET") {
      return Response.json({
        service: "Current Affairs BD One-Click Manager",
        ready: Boolean(env.GITHUB_TOKEN),
        message: env.GITHUB_TOKEN ? "Backend configured" : "GitHub credential setup required"
      }, { headers: cors });
    }
    if (url.pathname !== "/update" || request.method !== "POST") {
      return new Response("Not found", { status: 404, headers: cors });
    }
    if (!env.GITHUB_TOKEN) {
      return Response.json({
        ok: false,
        code: "SETUP_REQUIRED",
        message: "Add the GITHUB_TOKEN Worker secret before updates can run."
      }, { status: 503, headers: { ...cors, "Content-Type": "application/json" } });
    }
    if (Date.now() - lastAcceptedAt < 60000) {
      return Response.json({ ok: false, code: "COOLDOWN", message: "Please wait one minute before requesting another update." }, { status: 429, headers: { ...cors, "Content-Type": "application/json" } });
    }
    lastAcceptedAt = Date.now();

    const github = await fetch(
      "https://api.github.com/repos/Tanin2001/current-affairs-bd/actions/workflows/live-updates.yml/dispatches",
      {
        method: "POST",
        headers: {
          "Authorization": "Bearer " + env.GITHUB_TOKEN,
          "Accept": "application/vnd.github+json",
          "X-GitHub-Api-Version": "2026-03-10",
          "Content-Type": "application/json",
          "User-Agent": "Current-Affairs-BD-One-Click-Manager"
        },
        body: JSON.stringify({ ref: "main", inputs: { priority_only: true } })
      }
    );

    const responseText = await github.text();
    let dispatch = {};
    if (responseText) {
      try { dispatch = JSON.parse(responseText); } catch (_) { dispatch = {}; }
    }
    // GitHub's current REST docs return 200 with a workflow_run_id.
    // Keep 204 compatible with older API behavior as well.
    if (github.status !== 200 && github.status !== 204) {
      return Response.json({
        ok: false,
        code: "GITHUB_ERROR",
        status: github.status,
        detail: responseText.slice(0, 300)
      }, { status: 502, headers: { ...cors, "Content-Type": "application/json" } });
    }
    return Response.json({
      ok: true,
      status: "queued",
      workflowRunId: dispatch.workflow_run_id || null,
      runUrl: dispatch.run_url || null,
      htmlUrl: dispatch.html_url || null
    }, { headers: cors });
  }
};
