# Notes for Claude

This repository is **Repline**; everything lives in `daily-pro-routine/`. Repline and the old KREVO project are separate; never mix them.

**Feature details live in `daily-pro-routine/NOTES.md`** (internals, function names, tables, owner decisions per feature). Grep it for the feature before changing anything. Add a short entry there after each release; keep this file short.

## How the owner wants to work

- Reply in **German**, short and clear, critical and helpful (no cheering). App, website, posts: **English**, Apple-style.
- **Black and white only.** No blue/cyan/purple. Accent `--blue` is white `#f5f5f7` with black text; set types `--c1..--c5` grey. Allowed: gold/silver/bronze on the podium, green = done, red = danger, orange only inside the Mind focus games. **Glass** style only for the "now" step on Today and the key buttons (`#plan-start`, `#co-build`, `#co-start`, `#wu-go`, Today step button).
- **No slogan filler** anywhere (app, bots, posts). Plain facts or nothing.
- **Nothing that costs money** without asking first (hosting, storage, paid APIs, credits).
- **Hosting only on Cloudflare** (Pages + R2). GitHub only stores code. No code signing for Windows.
- **Preview first** (an Artifact) before building a bigger new feature; build after the owner approves.
- **Never ask for tokens or secrets in chat.** Keep the owner's email and personal details private.
- **After every release:** (1) Discord post in #announcements, ping the Updates role `<@&1570387326834581535>`, short English, always with images (Playwright demo screenshots or a small graphic, multipart `files[0]`); (2) one `news_posts` row (image ~25 KB in `daily-pro-routine/news/`, deploy the image first); (3) update the bot FAQ (`supabase/functions/ask/index.ts`) and `supabase/functions/ai/knowledge.ts`, then deploy them.
- **Fix what is stale on your own** (texts, bots, scheduled tasks, prices, perks, notes) and tell the owner what changed. Check consequences.
- **Git:** work on the session branch, commit and push; when a task is live, open a PR into `main` and merge it (standing OK). No model names in commits.

## Stack

- Website https://repline.pages.dev (Cloudflare Pages, one worker file, must stay under 3 MB gzipped). Windows app: Electron (`daily-pro-routine/desktop/`, version in `package.json`), auto-updates from R2.
- `daily-pro-routine/index.html` is the whole app (single file). Render player text with `esc()`.
- Supabase project `wjwjvwjwlipjxsgufffj`, Discord sign-in. Migrations `daily-pro-routine/supabase/0NN_*.sql` in order (apply with MCP `apply_migration`, keep the file). Edge functions in `supabase/functions/*` (deploy with MCP `deploy_edge_function`, full file contents, `verify_jwt: false` except `join`). Background calls use `private.cron_headers()` and check `x-cron-key`.
- AI: edge function `ai`, Google Gemini free tier (no billing account). Cups: Cito API free plan (500 calls/month).
- Plans: Free / Standard €3.99 (€29.99/yr) / Pro €6.99 (€49.99/yr). **Payments not live.** Free Pro (extended 11 Dec 2026, 049): Pro free for everyone signed in until 13 Feb 2027 00:00 Berlin (`LAUNCH_END`, `effective_plan()`, `grant_plan_later()`); task `trig_01Sk5ecjDTpg1mFZYAbPasRc` posts the end on 13 Feb 2027. Open: owner sets up tax/payments; Founding Player (gold name for sign-ups before the end) is a preview, not built.
- Overlay: free for everyone signed in (Chime, Wave/Minimal); Standard adds every sound and animation, Pro own sound (1.43.0). Phone remote for console. Personal Plan: Free 1/week, Standard 1/day, Pro 3/day (`coach_use`); the after-routine "next session" plan is free. Invite: 7 days Standard for both per friend after their first routine (`claim_rewards`, 046).

## Tools and release

- `tools/build_app.py` builds `app/` and `desktop/app/` (+ SEO pages via `build_seo.py`). Local test: `python3 -m http.server 8765 -d daily-pro-routine/app`; demo signed-in mode in Playwright: block `/supabase/` routes and set localStorage `rl.account`.
- **Before raising the version:** `git fetch origin main` and compare `desktop/package.json` there; other sessions release too (9 Dec 2026 two sessions both shipped "1.42.0").
- Release: build → (Windows only when app code changed: raise `desktop/package.json` version and `SITE.download.version` in `index.html`, push; the installer builds on `.github/workflows/windows-build.yml`; download the `windows-installer` artifact, then `tools/publish_windows.py <dist>`) → `bash tools/deploy.sh preview` / `production` → commit, push, PR, merge → Discord + news + FAQ/knowledge.
- Cloudflare and Discord bot tokens are network secrets on this environment (send `Authorization: Bot x`, the proxy fills it in).
- Discord: server `1570385914096783381`, bot/app `1570194691465420870`, #announcements `1570387421269467186`, #report-a-bug `1572181354353926165`, #suggest-a-feature `1572183657177940049`, #ask-a-question `1572188220970635324`, #download `1570387423895224410`, invite https://discord.gg/3WeFB27Nk9.
- Routines: change them in the Routine Studio (`#studio`, table `routine_catalog`), not in `index.html` (only the fallback).

## Marketing

- TikTok via the vidIQ connector; **only drafts, never publish**; the owner approves every post. Daily TikTok task and the 3-a-day rule: see `NOTES.md` ("TikTok"). Storyboard Artifact first for every video. **Before every storyboard, run the self-review in `marketing/learnings.md` (hook, purpose in 2 s, Fortnite in frame 1, ≤15 s) and fix it yourself; the owner will not catch it for you.** Every finished video comes with its caption in one code block (hook + short line + "save it" + question + hashtags, English).
- Outreach to creators/coaches must say plainly that Repline earns nothing yet, so creator codes only pay out later.

## Other docs

`daily-pro-routine/BACKLOG.md` (done/open), `DISCORD.md` (server setup), `COACH.md` (owner's coaching rules), `APPS.md` (older app overview, partly outdated).
