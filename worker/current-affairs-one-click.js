let lastAcceptedAt = 0;
const ORIGIN = "https://tanin2001.github.io";

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const cors = {
      "Access-Control-Allow-Origin": ORIGIN,
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin"
    };

    if (request.method === "OPTIONS") {
      if (origin && origin !== ORIGIN) return new Response("Forbidden", { status: 403 });
      return new Response(null, { status: 204, headers: cors });
    }

    const url = new URL(request.url);
    if (url.pathname !== "/health" && url.pathname !== "/update") {
      return new Response("Not found", { status: 404, headers: cors });
    }
    if (origin && origin !== ORIGIN) return new Response("Forbidden", { status: 403, headers: cors });

    if (request.method === "GET" && url.pathname === "/health") {
      return Response.json({
        service: "Current Affairs BD One-Click Manager",
        ready: Boolean(env.GITHUB_TOKEN),
        message: env.GITHUB_TOKEN ? "Backend configured" : "GitHub credential setup required"
      }, { headers: cors });
    }

    if (request.method !== "POST" || url.pathname !== "/update") {
      return new Response("Method not allowed", { status: 405, headers: cors });
    }
    if (!env.GITHUB_TOKEN) {
      return Response.json({
        ok: false,
        code: "SETUP_REQUIRED",
        message: "Backend credential setup is required before updates can run."
      }, { status: 503, headers: cors });
    }

    const now = Date.now();
    if (now - lastAcceptedAt < 60000) {
      return Response.json({
        ok: false,
        code: "COOLDOWN",
        message: "Please wait one minute before requesting another update."
      }, { status: 429, headers: cors });
    }
    lastAcceptedAt = now;

    const response = await fetch(
      "https://api.github.com/repos/Tanin2001/current-affairs-bd/actions/workflows/live-updates.yml/dispatches",
      {
        method: "POST",
        headers: {
          "Authorization": "Bearer " + env.GITHUB_TOKEN,
          "Accept": "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
          "Content-Type": "application/json",
          "User-Agent": "Current-Affairs-BD-One-Click-Manager"
        },
        body: JSON.stringify({ ref: "main" })
      }
    );

    if (response.status !== 204) {
      const detail = await response.text();
      return Response.json({
        ok: false,
        code: "GITHUB_ERROR",
        message: "GitHub could not start the update workflow.",
        status: response.status,
        detail: detail.slice(0, 300)
      }, { status: 502, headers: cors });
    }

    return Response.json({
      ok: true,
      status: "queued",
      message: "Website update workflow started. New data appears after collection and publishing finish."
    }, { headers: cors });
  }
};
