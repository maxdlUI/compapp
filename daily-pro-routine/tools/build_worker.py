"""Packs the built web app (app/) into one Cloudflare Pages _worker.js that serves every file itself.
Used for publishing through the Cloudflare API with a Pages-only token (no separate asset upload).

Usage:  python3 tools/build_worker.py   ->  writes dist-worker/_worker.js
"""
import base64, json, mimetypes, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "app")
OUT = os.path.join(ROOT, "dist-worker")

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".webmanifest": "application/manifest+json",
         ".png": "image/png", ".webp": "image/webp", ".woff2": "font/woff2", ".ico": "image/x-icon", ".svg": "image/svg+xml", ".json": "application/json", ".css": "text/css; charset=utf-8", ".xml": "application/xml; charset=utf-8", ".txt": "text/plain; charset=utf-8"}
NO_CACHE = {"/index.html", "/sw.js", "/manifest.webmanifest", "/sitemap.xml", "/robots.txt"}

REL = json.load(open(os.path.join(ROOT, "release.json")))

files = {}
for dirpath, _, names in os.walk(APP):
    for n in names:
        if n == "_headers":
            continue
        full = os.path.join(dirpath, n)
        rel = "/" + os.path.relpath(full, APP).replace(os.sep, "/")
        ext = os.path.splitext(n)[1].lower()
        ctype = TYPES.get(ext) or mimetypes.guess_type(n)[0] or "application/octet-stream"
        cache = "no-cache" if rel in NO_CACHE else "public, max-age=86400"
        files[rel] = {"t": ctype, "c": cache, "b": base64.b64encode(open(full, "rb").read()).decode("ascii")}

worker = """// Repline web app, served from one Pages worker. Built by tools/build_worker.py; do not edit by hand.
const FILES = %s;
const RELEASE = %s;
const bin = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
const cache = new Map();
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (request.method !== "GET" && request.method !== "HEAD") return new Response("Method not allowed", { status: 405 });
    let path = decodeURIComponent(url.pathname);
    // Windows app: installer + update feed, streamed from the private R2 bucket (binding DOWNLOADS). No public bucket link exists.
    //   /download/windows            -> newest installer (website button, Discord)
    //   /download/win/latest.yml     -> update feed the installed app checks (electron-updater, generic provider)
    //   /download/win/<installer>    -> the installer named in that feed
    const W = RELEASE.windows;
    if (path === "/download/win/latest.yml") return new Response(request.method === "HEAD" ? null : RELEASE.latestYml, { headers: { "content-type": "text/yaml; charset=utf-8", "cache-control": "no-store" } });
    if (path === "/download/windows" || path === "/download/windows/" || path === "/download/win/" + W.filename) {
      if (!env || !env.DOWNLOADS) return new Response("Download is not available right now.", { status: 503, headers: { "content-type": "text/plain" } });
      const head = { "content-type": "application/octet-stream", "content-disposition": `attachment; filename="${W.filename}"`, "cache-control": "no-store", "x-content-type-options": "nosniff" };
      if (request.method === "HEAD") return new Response(null, { headers: { ...head, "content-length": String(W.bytes) } });
      // Count site downloads for the dev Insights page (not the auto-updates, they use /download/win/<file>).
      if (path !== "/download/win/" + W.filename && ctx && ctx.waitUntil) ctx.waitUntil(fetch("https://wjwjvwjwlipjxsgufffj.supabase.co/rest/v1/rpc/count_download", { method: "POST", headers: { apikey: "sb_publishable_xA1CO4em6oz2mocDqBC5jg_4WhlX13q", "content-type": "application/json" }, body: "{}" }).catch(() => {}));
      // Served from Cloudflare's edge cache when it can, so many downloads (or someone hammering the link)
      // don't turn into many R2 reads. The cache key carries the version, so a new release is never stale.
      const ck = new Request("https://repline-cache.internal/dl/" + RELEASE.version + "/" + W.filename);
      let cache = null;
      try { cache = caches.default; const hit = await cache.match(ck); if (hit) return new Response(hit.body, { headers: { ...head, "content-length": hit.headers.get("content-length") || String(W.bytes) } }); } catch (e) { cache = null; }
      const obj = await env.DOWNLOADS.get(W.key);
      if (!obj) return new Response("Download is not available right now.", { status: 404, headers: { "content-type": "text/plain" } });
      if (cache) {
        const [a, b] = obj.body.tee();
        const put = cache.put(ck, new Response(b, { headers: { "content-type": "application/octet-stream", "content-length": String(obj.size), "cache-control": "public, max-age=2592000" } })).catch(() => {});
        if (ctx && ctx.waitUntil) ctx.waitUntil(put);
        return new Response(a, { headers: { ...head, "content-length": String(obj.size), etag: obj.httpEtag } });
      }
      return new Response(obj.body, { headers: { ...head, "content-length": String(obj.size), etag: obj.httpEtag } });
    }
    // /api/pulse: public numbers for the owner's iPhone widget (RPC public_pulse, 051), cached 60 s at the edge
    if (path === "/api/pulse") {
      const ck = new Request("https://repline.pages.dev/api/pulse");
      let cache = null;
      try { cache = caches.default; const hit = await cache.match(ck); if (hit) return hit; } catch (e) { cache = null; }
      const r = await fetch("https://wjwjvwjwlipjxsgufffj.supabase.co/rest/v1/rpc/public_pulse", { method: "POST", headers: { apikey: "sb_publishable_xA1CO4em6oz2mocDqBC5jg_4WhlX13q", "content-type": "application/json" }, body: "{}" });
      if (!r.ok) return new Response(JSON.stringify({ error: "upstream" }), { status: 502, headers: { "content-type": "application/json", "cache-control": "no-store" } });
      const res = new Response(await r.text(), { headers: { "content-type": "application/json", "cache-control": "public, max-age=60", "access-control-allow-origin": "*" } });
      if (cache && ctx && ctx.waitUntil) ctx.waitUntil(cache.put(ck, res.clone()));
      return res;
    }
    if (path.indexOf("/download/") === 0 && path !== "/download/windows.json") return new Response("Not found", { status: 404, headers: { "content-type": "text/plain" } });
    if (path === "/download/windows.json") return new Response(JSON.stringify({ version: RELEASE.version, url: "/download/windows", bytes: RELEASE.windows.bytes }), { headers: { "content-type": "application/json", "cache-control": "no-cache" } });
    if (path === "/" || path === "") path = "/index.html";
    // Public pages live at /routines/<slug>/ (file .../index.html). Without the slash, redirect so there is one URL.
    if (!FILES[path] && FILES[path + "/index.html"]) return Response.redirect(url.origin + path + "/" + url.search, 301);
    if (path.endsWith("/") && FILES[path + "index.html"]) path = path + "index.html";
    let f = FILES[path];
    let status = 200;
    if (!f) { if (/\\.[a-z0-9]+$/i.test(path)) return new Response("Not found", { status: 404, headers: { "content-type": "text/plain" } }); f = FILES["/index.html"]; status = path.indexOf("/auth/") === 0 || path.indexOf("/r/") === 0 ? 200 : 404; path = "/index.html"; }
    if (!cache.has(path)) cache.set(path, bin(f.b));
    const headers = { "content-type": f.t, "cache-control": f.c, "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "x-frame-options": "DENY", "content-security-policy": "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=()", "strict-transport-security": "max-age=31536000" };
    return new Response(request.method === "HEAD" ? null : cache.get(path), { status, headers });
  }
};
""" % (json.dumps(files, separators=(",", ":")), json.dumps(REL))

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "_worker.js"), "w", encoding="utf-8").write(worker)
print("dist-worker/_worker.js", round(len(worker) / 1024), "KB,", len(files), "files")
