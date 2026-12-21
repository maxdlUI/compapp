"""Builds the installable Repline web app (app/) and the Windows desktop app source (desktop/app/)
from the single page source daily-pro-routine/index.html.

Usage:  python3 tools/build_app.py
Then deploy the app/ folder to any HTTPS host (for example Netlify or repline.gg).
"""
import json, os, re, shutil, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "index.html")
APP = os.path.join(ROOT, "app")
DESK = os.path.join(ROOT, "desktop", "app")

src = open(SRC, encoding="utf-8").read()
cut = src.index('<svg width="0"')
head, body = src[:cut], src[cut:]
head = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\n?', "", head)

HEAD_TOP = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b1528">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="https://repline.pages.dev/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Repline">
<meta property="og:title" content="Repline · Fortnite practice routines with timers and map codes">
<meta property="og:description" content="Daily pro routines set by set: timers, map codes, KovaaK's playlists, a free crosshair and an in-game overlay for Windows.">
<meta property="og:url" content="https://repline.pages.dev/">
<meta property="og:image" content="https://repline.pages.dev/img/og.jpg?v=151">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Repline">
<style>
:root { padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }
body { margin: 0; }
img { max-width: 100%; }
[hidden] { display: none !important; }
@media (hover: hover) and (pointer: fine) {
  ::-webkit-scrollbar { width: 10px; height: 10px; }
  ::-webkit-scrollbar-track { background: #0b1528; }
  ::-webkit-scrollbar-thumb { background: #ffffff2e; border-radius: 99px; border: 2px solid #0b1528; }
  ::-webkit-scrollbar-thumb:hover { background: #ffffff4d; }
}
</style>
"""

SW_REG = """
<script>
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
  addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
}
</script>
"""

page = HEAD_TOP + head + "</head>\n<body>\n" + body + SW_REG + "</body>\n</html>\n"

os.makedirs(APP, exist_ok=True)
open(os.path.join(APP, "index.html"), "w", encoding="utf-8").write(page)

manifest = {
    "name": "Repline",
    "short_name": "Repline",
    "description": "Daily Pro Routine. Pick a goal, pick a length, train set by set.",
    "id": "./",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "orientation": "any",
    "background_color": "#0b1528",
    "theme_color": "#0b1528",
    "categories": ["games", "sports", "productivity"],
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    ],
    "shortcuts": [
        {"name": "Start routine", "url": "./#goal", "icons": [{"src": "icons/icon-192.png", "sizes": "192x192"}]}
    ]
}
open(os.path.join(APP, "manifest.webmanifest"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2) + "\n")

IMG = os.path.join(ROOT, "img")
if os.path.isdir(os.path.join(APP, "img")):
    shutil.rmtree(os.path.join(APP, "img"))
if os.path.isdir(IMG):
    shutil.copytree(IMG, os.path.join(APP, "img"))
VOICE = os.path.join(ROOT, "voice")  # In-game Coach voice lines (ElevenLabs), small mono mp3
if os.path.isdir(os.path.join(APP, "voice")):
    shutil.rmtree(os.path.join(APP, "voice"))
if os.path.isdir(VOICE):
    shutil.copytree(VOICE, os.path.join(APP, "voice"))
ICONS = os.path.join(ROOT, "icons")  # app icons (source; app/ is build output)
if os.path.isdir(os.path.join(APP, "icons")):
    shutil.rmtree(os.path.join(APP, "icons"))
shutil.copytree(ICONS, os.path.join(APP, "icons"))
VENDOR = os.path.join(ROOT, "vendor")
if os.path.isdir(os.path.join(APP, "vendor")):
    shutil.rmtree(os.path.join(APP, "vendor"))
if os.path.isdir(VENDOR):
    shutil.copytree(VENDOR, os.path.join(APP, "vendor"), ignore=shutil.ignore_patterns("*.txt"))
files = ["./", "index.html", "manifest.webmanifest"] + (["img/" + f for f in sorted(os.listdir(IMG)) if f.endswith("-s.webp")] if os.path.isdir(IMG) else []) + (["vendor/" + f for f in sorted(os.listdir(os.path.join(APP, "vendor")))] if os.path.isdir(os.path.join(APP, "vendor")) else []) + ["icons/" + f for f in sorted(os.listdir(os.path.join(APP, "icons"))) if f.endswith(".png")]
version = hashlib.sha1(page.encode("utf-8")).hexdigest()[:10]
sw = f"""// Repline service worker: keeps the app working offline.
const CACHE = "repline-{version}";
const FILES = {json.dumps(files)};
self.addEventListener("install", (e) => {{ e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); }});
self.addEventListener("activate", (e) => {{ e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())); }});
self.addEventListener("fetch", (e) => {{
  const r = e.request;
  if (r.method !== "GET" || new URL(r.url).origin !== location.origin) return;
  if (r.mode === "navigate") {{
    const app = /^\\/(index\\.html)?$/.test(new URL(r.url).pathname);
    e.respondWith(fetch(r).then((res) => {{ if (app && res.ok) {{ const copy = res.clone(); caches.open(CACHE).then((c) => c.put("index.html", copy)); }} return res; }}).catch(() => caches.match(app ? "index.html" : r).then((hit) => hit || caches.match("index.html"))));
    return;
  }}
  e.respondWith(caches.match(r).then((hit) => hit || fetch(r)));
}});
// Training reminders sent by the "remind" edge function
self.addEventListener("push", (e) => {{
  let d = {{}}; try {{ d = e.data ? e.data.json() : {{}}; }} catch (x) {{}}
  e.waitUntil(self.registration.showNotification(d.title || "Repline", {{ body: d.body || "", icon: "icons/icon-192.png", badge: "icons/icon-192.png", tag: "repline-reminder", data: {{ url: d.url || "./" }} }}));
}});
self.addEventListener("notificationclick", (e) => {{
  e.notification.close();
  e.waitUntil(self.clients.matchAll({{ type: "window", includeUncontrolled: true }}).then((ws) => {{ for (const w of ws) if ("focus" in w) return w.focus(); return self.clients.openWindow((e.notification.data && e.notification.data.url) || "./"); }}));
}});
"""
open(os.path.join(APP, "sw.js"), "w", encoding="utf-8").write(sw)

# Netlify / static host niceties
open(os.path.join(APP, "_headers"), "w").write("/sw.js\n  Cache-Control: no-cache\n/manifest.webmanifest\n  Content-Type: application/manifest+json\n")

# News tab screenshots (news_posts.image points to https://repline.pages.dev/news/...). Website only; the Windows app loads them from the site.
NEWSDIR = os.path.join(ROOT, "news")
if os.path.isdir(os.path.join(APP, "news")):
    shutil.rmtree(os.path.join(APP, "news"))
if os.path.isdir(NEWSDIR):
    shutil.copytree(NEWSDIR, os.path.join(APP, "news"))

# Owner's private TV dashboard (/tv, data needs the key in the link). Website only.
TV = os.path.join(ROOT, "tv")
if os.path.isdir(os.path.join(APP, "tv")):
    shutil.rmtree(os.path.join(APP, "tv"))
if os.path.isdir(TV):
    shutil.copytree(TV, os.path.join(APP, "tv"))

# Stream overlay for OBS (/obs). Website only.
OBS = os.path.join(ROOT, "obs")
if os.path.isdir(os.path.join(APP, "obs")):
    shutil.rmtree(os.path.join(APP, "obs"))
if os.path.isdir(OBS):
    shutil.copytree(OBS, os.path.join(APP, "obs"))

# Public pages for search engines (routines, map codes, sitemap). Website only.
import subprocess, sys
subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_seo.py")], check=True)

# Desktop copy (Electron loads it from disk; no service worker needed there)
if os.path.isdir(DESK):
    shutil.rmtree(DESK)
shutil.copytree(APP, DESK, ignore=shutil.ignore_patterns("sw.js", "_headers", "tv", "obs", "routines", "map-codes", "robots.txt", "sitemap.xml"))
print("built app/ and desktop/app/ · cache", version)
