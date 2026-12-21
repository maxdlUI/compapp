# Repline: everything Claude needs (single source, 12 Dec 2026)

Repo = **Repline**, all code in `daily-pro-routine/`. Never mix with the old KREVO project. Older detail: git history (NOTES.md, BACKLOG.md etc. were removed 12 Dec 2026).

## Owner rules
- Reply in **German, very short**: result + open questions only. Critical, no cheering. App/site/posts in **English**, Apple-style, plain facts, **no slogans**. Never invent facts.
- **Design since 1.49.0 (owner 19 Dec): Codex looks Smoked Glass (default) / Obsidian Gold in Profile → Appearance; keep them.** Older rule: Accent `--blue` = white `#f5f5f7` with black text; `--c1..--c5` grey. Allowed colours: gold/silver/bronze (podium, Founding Player), green = done, red = danger, orange only in Mind focus games. **One button style** (1.48.0): primary = solid white `#f5f5f7` with black text (one per card, start buttons get the arrow), secondary = solid `#2c2c2e`, text buttons = grey text without underline, danger red. No rims, gradients or glass on buttons. Today "now" step looks like the cup card (dark radial gradient, no glass).
- **Nothing that costs money** without asking. Hosting only Cloudflare (Pages + R2). No Windows code signing.
- **Preview first** (Artifact) for bigger features; build after OK.
- Never ask for tokens/secrets in chat. Keep the owner's email/personal data private.
- Fix stale things yourself (texts, bots, tasks, perks) and say what changed.
- Git: session branch → commit, push → PR into `main` and merge (standing OK). Only `gh api` REST works. No model names in commits.

## Product (https://repline.pages.dev)
Daily Fortnite training: pick a routine, play set by set with timers, map codes (copy) and KovaaK's playlist codes. Web (PC/Mac/phone) + Windows app (Electron, overlay). Sign-in with Discord; guests can train (not counted). Never touches Fortnite (no ban risk).
- **Routines** (`routine_catalog`, edit in Routine Studio `#studio`, dev only; `index.html` holds only a fallback): Quick Start 15 min (`#quick`, first routine), Quick: Aim, Quick: Mechanics, Daily Pro Routine (Short 30/Normal 60/Long 90/Pro day ~4 h/Full day 8.5 h), Cup warm-up (15/30/60). Free = Short versions. Sets: Tjino Tracking/Updated (KovaaK's, mouse only), V5 Aim, Edit wall, Freebuild 90%/fast, Piece control, 1v1 Build Fights, Turtle Fights, Pro/Clutch Realistics, Ranked with one focus, Scrims, VOD review, Fix drill. 30 s break between sets. Skip/back/end any time; every minute counts (server heartbeat `run_beat`, `server_minutes()`).
- **Own routines**: Free 1, Standard 2, Pro unlimited; share/import by code (`custom_routines`).
- **Training plans** (1.47.0): Quick: Aim / Quick: Mechanics / Daily Pro Routine (length page "Or train it over time") and Personal Plan result ("Recommended: train this for 4 weeks") → 7 days / 2 weeks / 4 weeks, 3–6 sessions a week, same time each session. Phases base → build → push → test (last session = session 1); harder not longer: Freebuild 100→110→120%, harder map variants (`PROG_HARD`), mixed order, drill minutes move to fights/live in push/test. "Too easy" 2× = level up, "Too hard" = level down. Saved in `settings.programs` (synced via user_state), shown first in My routines (Continue / End plan, don't count against the routine limit) and on Today. Max 3 running. Free: 7 days only after Free Pro. Code: `prog*` functions in index.html, goal id `prog-<id>`, length `s<n>`.
- **Personal Plan** (`#ai`): time 15–90 min + free text → routine from catalog sets (COACH logic on device + Gemini reads the text). Free 1/week, Standard 1/day, Pro 3/day (`coach_uses`). Repline Bot chat gives tips per set and after the routine (40 AI calls/player/day, `ai_use`). Can be saved to My routines.
- **Your next session** (free): after each routine 2 questions → next routine (15–60 min); optional Discord DM at a chosen time with "Start my plan" (`#next`, `next_plans`). Same weak spot 3×/week = harder.
- **Coach logic (owner)**: order aim → mechanics → fights → live → review; 1 h default = 15 min each aim/mech/fights/ranked; <35 min no live; drills ≤15 min; 5 min break per hour; Freebuild 90% in every routine; cup day = warm-up only ≤60 min; weak spots map to sets (edits → Edit wall/Freebuild 90%, box fights → Turtle/Piece control, aim → Tjino/V5/1v1, nerves → ranked focus/Clutch); "good in creative, bad in game" → cap 60 FPS + worse subregion; bad crosshair → Radar/V5 map.
- **Elo/ranks**: 1000 + 1/min + 10/full routine + 5/training day + 30 once. Rookie, Grinder 1300, Contender 2200, Semi-Pro 4000, Pro 8200, Elite 19000; new rank gives plan days once (`grant_plan_later`, start after Free Pro). XP/levels on done page + training fact with source.
- **Leaderboard**: tabs Elo (default), This week/This month (playtime). Prizes: monthly #1 3 mo Pro, #2–3 1 mo Pro, #4–10 1 mo Standard; weekly Top 3 Discord shout-out (`claim_rewards`). Verified mark = Windows app saw Fortnite/KovaaK's running. Devs shown, never get prizes.
- **Today**: day path (warm-up/routine/cool-down), cup calendar (Cito API → `cups`, region button, "expected" weekly cups, cash cups first `cupTier()`), "Remind me 45 min before" DM, team tasks, next plan, news card.
- **Mind & Body** (`#mind`): Cup head (Mental warm-up 5 min, Calm hands 2 min, Between games 60 s), breathing (box, sighing, long exhale free; rest Pro), focus games, 3D hand & arm warm-up (3/6 min).
- **In-game Tools** (`#cue`): Focus Cue (voice cue word), Focus Tunnel (Windows, darkens edges; Pump Mode), Look Around (voice callouts). Voices in `voice/`.
- **Crosshair + Game Mode** (1.50.0, in `#cue`, route `#crosshair`): crosshair free for everyone forever (no plan lock), `settings.crosshair` (list ≤8, slots keys 1–6 via uiohook ids `k2..k7`, hide `k66`=F8, x/y), drawn by `desktop/crosshair.html` (HUD window, click-through) only while Fortnite is in front. Game Mode (`settings.gameMode`): `desktop/guard/guard.c` → `repline-guard.exe` (built in windows-build.yml with gcc, `extraResources`), WH_KEYBOARD_LL blocks Win (double tap passes), Alt+Tab, Alt+Esc, Ctrl+Esc only when Fortnite is foreground; also reports foreground for the crosshair; hotkey `gameMode` Ctrl+Shift+F10 (works even with hotkeys off while on). Never tested on a real PC by us.
- **Teams** (`#teams`): Duo/Trio, ≤2 coaches, free; coach sees stats, notes, assigns routines, focus of the week, team cup, post-cup review. RPCs `team_*`.
- **Profile**: player card + Account, Training (reminders, breaks, region, tracking), Overlay & sound, Friends & codes (invite, creator code), Keybinds (all hotkeys, synced `settings.keys`), Help (bug, idea, privacy, version).
- **More** (`#more`, 1.48.0): live tiles (breathing orb, tunnel, equalizer, plan, news, plans), Discord card with live member count (public invite API), Windows card with overlay mock. Tabs: News, Mind & Body, In-game Tools, Music, Plans.
- **Music** (`#music`, free, tab in More since 1.48.0, not in the sidebar): MP3 folder on PC, own playlists, player bar, ducking; overlay song line; hotkeys. Web: Chrome/Edge only.
- **Phone remote** (`#remote`, free): control a PC routine from the phone (6-digit code/QR, `remote_*`).
- **Stats, Aim** (`#aim`, KovaaK's results from Windows app), **Friends**, **News** (`#news`, `news_posts`), **Get the app** (`#get`, "Send it to my PC"), **Plans**, **Insights** (`#insights`, dev only: funnel, events, verdicts), **TV** (`/tv/`, owner only, key in `private.app_keys`, never share).
- **Invite**: friend signs up via link + first routine → 7 days Standard for both; 3 friends on 3 days → +1 month Standard.
- Removed on purpose (don't bring back): Map tab, drops/cosmetics, streaks/badges, Free/Competitive Play, Fortnite stats, teaser, winter snow/snowman/easter eggs (owner 19 Dec 2026).

## Plans and Free Pro
Free / Standard €3.99 (€29.99/yr) / Pro €6.99 (€49.99/yr). **Payments not live.** Free Pro for everyone signed in until **13 Feb 2027 00:00 Berlin** (`LAUNCH_END` in index.html, `effective_plan()`, migration 049). Overlay free signed in (Chime, Wave/Minimal); Standard all sounds/animations; Pro own sound.

## Tech
- `daily-pro-routine/index.html` = whole app (single file). Render player text with `esc()`. Separate script blocks: ReplineFX, Mind, Warm, Cue, Head, Keys, Music.
- Build `python3 tools/build_app.py` → `app/` + `desktop/app/` (+ SEO pages). Local: `python3 -m http.server 8765 -d daily-pro-routine/app`; Playwright: `serviceWorkers:'block'`, abort `/supabase/`, set localStorage `rl.account` for signed-in demo.
- Deploy `bash tools/deploy.sh preview|production` (Cloudflare Pages, one worker file, ~5.3 MB raw / ~3.3 MB gzipped; still deploys, keep it small).
- Windows: `desktop/` (Electron, `main.js`, overlay, tunnel). Normal Windows title bar, dark (`nativeTheme`); the hidden bar of 1.48.0 (`titleBarStyle: hidden`) kept the window from opening on Windows, never again. F11 full screen. Version in `desktop/package.json` + `SITE.download.version`. Before raising: `git fetch origin main`, compare version (other sessions release too). Push → `.github/workflows/windows-build.yml` builds → download artifact `windows-installer` → `python3 tools/publish_windows.py <dir>` (R2 + release.json). Only when app code changed.
- Supabase `wjwjvwjwlipjxsgufffj`: migrations `daily-pro-routine/supabase/0NN_*.sql` in order (latest 051; MCP `apply_migration`, keep the file). RLS everywhere; helpers not callable via API.
- Edge functions (`supabase/functions/*`, MCP `deploy_edge_function`, full file, `verify_jwt:false` except `join`; background calls use `private.cron_headers()` + check `x-cron-key`):
  - `ai`: Gemini free tier (no billing). Modes ask/plan/chat. Facts in `ai/knowledge.ts`.
  - `ask`: #ask-a-question bot (every minute): AI answer first, then FAQ, else DM devs; also welcome/day-3/comeback DMs.
  - `discord`: Interactions endpoint: bug reports (#report-a-bug, `/bug`, threads, dev status buttons), ideas (#suggest-a-feature, `/idea`, upvotes), giveaway buttons.
  - `cups`: Cito sync every 2 h (free plan 500 calls/mo, never more often) + due DMs (cup 45 min, `pc:*`, `next:plan`).
  - `remind`: daily reminders (Discord DM / web push) every 5 min, gift DMs.
  - `join`: adds player to the Discord server on sign-in (scope `guilds.join`), welcome DM.
  - `community` (051): rank roles from Elo (hourly, only changes, table `discord_ranks`), #cups post daily 09:00 Berlin, #leaderboard weekly Top 3 Mon 18:00 + monthly winners on the 1st 18:05 (`community_top`, devs excluded).
- pg_cron: rank-roles (hourly :23), cups-post (08:03 UTC), week-top (Mon 17:00 UTC), month-top (1st 17:05 UTC), concurrency (1 min), questions (1 min), cup-reminders (5 min), remind (5 min), giveaway (5 min, old, can go), cups (2 h), reclamp (hourly), events-cleanup (daily).
- Key tables: profiles, routine_runs, training_days, routine_catalog, custom_routines, coach_uses, ai_use, next_plans, cups, cup_reminders, teams*, remote, news_posts, notices (personal in-app messages, kind 'message'), bug_reports (+ideas), aim_scores, rewards, events/visit_counts.
- Secrets live in Supabase / env network secrets (Cloudflare, Discord: send `Authorization: Bot x`, proxy fills it).

## Discord
Server `1570385914096783381`, bot/app `1570194691465420870`, invite https://discord.gg/3WeFB27Nk9. Refresh 19 Dec 2026 (preview `marketing/discord-refresh/`). Channels: START HERE welcome, rules, #announcements `1570387421269467186`, #download `1570387423895224410`, #guide `1583640231918309549` (forum, read-only, one post per feature); COMPETE #leaderboard `1583640237098410267`, #cups `1583640244941758575` (bot only); COMMUNITY general, clips, #find-a-duo `1570387429331042425` (was lfg), my-routines forum `1583640257155305533` (old text channel my-routines-old read-only); HELP #ask-a-question `1572188220970635324`, #report-a-bug `1572181354353926165`, #suggest-a-feature `1572183657177940049`; partners `1570387452609433690`; voice Training 1/2, Duo · Trio · Squad, Cup lobby; private team-chat/dev-log. Texts in welcome/rules/download/partners-info are bot embeds with link buttons. Roles: Founder, Dev/Mod (light grey), Partner (silver), Founding Player `1581307727484035235` (gold name, no longer hoisted; `join` adds it on sign-in for accounts before LAUNCH_END), rank roles Elite/Pro/Semi-Pro/Contender/Grinder (hoisted greys)/Rookie (synced by `community`), Pro plan, Standard plan (renamed, no colour), Daily training (onboarding answer), Cup player, App updates `<@&1570387326834581535>`, region roles EU…Middle East (onboarding question 2). Emojis: repline, done, rank_*. Role order: bot role must be dragged to the top once by the owner, then positions can be set via API. Bot can only DM members (that's why `join`).

## After every release
1. Discord post in #announcements, ping `<@&1570387326834581535>`, short English, with an image (multipart `files[0]`).
2. One `news_posts` row (image ~25 KB in `daily-pro-routine/news/`, deploy first).
3. Update + deploy `ask/index.ts` FAQ and `ai/knowledge.ts`.
4. One line in "Status" below.

## Scheduled tasks
- `trig_017XkBUkkCRqC5X7QgaBbwBm` daily 20:42 Berlin: numbers + new bugs/ideas → DM devs (fires into the old session).
- `trig_01Sk5ecjDTpg1mFZYAbPasRc` 13 Feb 2027 09:00Z: "Free Pro ended" Discord post (checks LAUNCH_END first).

## Status
- 1.49.0 (Codex PR #103, 19 Dec): new design, Profile → Appearance with Smoked Glass (default, aurora + winter forest background) and Obsidian Gold (gold accents), local per browser/install. Owner wants this look (it replaces black-and-white). 1.49.1 (19 Dec): our old snow, snowman and easter eggs (1.34.0) removed. Released 19 Dec (site, Windows, bots, news, #announcements).
- 1.50.0 (21 Dec): Crosshair (Crosshair X-like, free) + Game Mode (anti tab-out). Released 21 Dec (site, Windows, bots, news #37, #announcements, #guide posts). Open: owner tests Game Mode/crosshair on a real Windows PC (unsigned app + keyboard hook: antivirus may flag repline-guard.exe).
- Live: website + Windows **1.50.0** (Free Pro until 12 Feb 2027). 1.45.0 = music, keybinds, performance.
- Numbers 11 Dec: 178 players, +14 in 24 h, +141 in 7 days, 80 active in 7 days, 19 started / 7 counted a routine in 24 h, 1089 min, referrals 0.
- 1.46.0 Founding Player (variant B): gold sweep name for accounts created before 13 Feb 2027 00:00 Berlin, forever. Server: `founded_month()`, `leaderboard.founded` (replaced unused name_color), `team_view` members `founded` (migration 050). Client: `fpName()`/`foundedOf()`, leaderboard, profile card pill, Teams, Free Pro bar + Plans text. Released 12 Dec (site, Windows, bots, news #31, #announcements). Discord role Founding Player: 130 members backfilled 12 Dec, new ones via `join`.
- 1.47.0 Training plans (15 Dec): see Product. Released 15 Dec (site, Windows, bots, news #32, #announcements). Concept page `marketing/multi-week/preview.html`.
- 1.48.0 Design (16 Dec): one button style, Today now step like cup card, More redesign with live tiles + new Discord/Windows cards, Music moved into More, Windows black title bar. Released 16 Dec (site, Windows, bots, news #33, #announcements). 1.48.1 (16 Dec): Windows window always shows (5 s fallback), second start shows it, quit exits after 6 s; start steps in %APPDATA%/Repline/updates.log. 1.48.2 (16 Dec): normal dark title bar again (1.48.0/1.48.1 did not open on Windows; stuck installs can't self-update → reinstall from /download/windows, posted in #announcements + news + bot FAQ `noopen`). Previews `marketing/more-redesign/`, `marketing/buttons/` (8 new ideas listed in more-redesign, owner to pick).
- Discord refresh live 19 Dec (channels, roles, guide, onboarding, emojis, `community` bot). Open: owner drags the Repline bot role to the top of the role list, then I sort the roles.
- Open (owner): which of the 20 ideas to build (`marketing/feature-ideas/preview.html`); tax/payments setup (suggested Paddle or Lemon Squeezy); Microsoft Store account.
- Outreach to creators must say Repline earns nothing yet (creator codes pay out later).
